"""
OCR pipeline — extract text from uploaded documents using Tesseract.

Celery task that:
1. Picks up documents where ocr_status='pending'
2. Runs Tesseract (Hindi + English) on the file
3. Stores ocr_text + structured data
4. Optionally runs AI extraction for key fields
"""
import logging
import os
import subprocess
import tempfile
from pathlib import Path
from celery import shared_task
from django.conf import settings

log = logging.getLogger(__name__)

try:
    import pytesseract
    from PIL import Image
    _OCR_AVAILABLE = True
except ImportError:
    _OCR_AVAILABLE = False
    log.warning('pytesseract/Pillow not installed — OCR disabled')


@shared_task(bind=True, max_retries=2, default_retry_delay=60)
def ocr_document(self, document_id: int):
    """Run OCR on a single document."""
    from apps.documents.models import Document
    try:
        doc = Document.objects.get(id=document_id)
    except Document.DoesNotExist:
        log.warning(f'OCR: document {document_id} not found')
        return

    if not _OCR_AVAILABLE:
        doc.ocr_status = 'skipped'
        doc.ocr_text = 'OCR not available — install pytesseract + tesseract-ocr'
        doc.save(update_fields=['ocr_status', 'ocr_text'])
        return

    if doc.ocr_status == 'done':
        log.info(f'OCR: document {document_id} already done')
        return

    doc.ocr_status = 'processing'
    doc.save(update_fields=['ocr_status'])

    try:
        text = _extract_text(doc)
        doc.ocr_text = text[:50000]  # Cap at 50K chars
        doc.ocr_status = 'done'
        doc.save(update_fields=['ocr_text', 'ocr_status'])
        # Optionally trigger AI extraction
        if text and len(text) > 50:
            extract_ai_fields.delay(document_id)
        log.info(f'OCR: document {document_id} extracted {len(text)} chars')
    except Exception as e:
        log.error(f'OCR failed for doc {document_id}: {e}')
        doc.ocr_status = 'failed'
        doc.ocr_text = f'OCR failed: {e}'
        doc.save(update_fields=['ocr_status', 'ocr_text'])
        raise self.retry(exc=e, countdown=60)


def _extract_text(doc) -> str:
    """Run Tesseract on document file. Supports PDF (via pdftoppm) + images."""
    file_path = doc.file.path if hasattr(doc.file, 'path') else None
    if not file_path or not os.path.exists(file_path):
        return ''

    ext = (doc.file_extension or '').lower()

    if ext == 'pdf':
        # Convert PDF pages to images first, then OCR each
        with tempfile.TemporaryDirectory() as tmpdir:
            # pdftoppm converts PDF to PPM images
            cmd = ['pdftoppm', '-r', '200', '-png', file_path, f'{tmpdir}/page']
            subprocess.run(cmd, check=True, capture_output=True)
            text_parts = []
            for img in sorted(Path(tmpdir).glob('page-*.png')):
                try:
                    img_text = pytesseract.image_to_string(
                        Image.open(img),
                        lang='eng+hin',
                        config='--psm 6',
                    )
                    text_parts.append(img_text)
                except Exception as e:
                    log.warning(f'OCR failed for image {img}: {e}')
            return '\n---PAGE BREAK---\n'.join(text_parts)
    elif ext in ('png', 'jpg', 'jpeg', 'tiff', 'bmp', 'gif'):
        return pytesseract.image_to_string(
            Image.open(file_path),
            lang='eng+hin',
            config='--psm 6',
        )
    elif ext in ('txt', 'md'):
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    else:
        # Unsupported format — skip
        return f'[Unsupported format: {ext}]'


@shared_task(bind=True, max_retries=1, default_retry_delay=120)
def extract_ai_fields(self, document_id: int):
    """Use AI to extract structured fields from OCR'd document text."""
    from apps.documents.models import Document
    from apps.ai.services import get_ai_provider
    import json

    try:
        doc = Document.objects.get(id=document_id)
    except Document.DoesNotExist:
        return

    if not doc.ocr_text or len(doc.ocr_text) < 50:
        return

    provider = get_ai_provider()
    if provider.name == 'stub':
        doc.ai_summary = '[Stub] Document text extracted. AI extraction requires configured provider.'
        doc.save(update_fields=['ai_summary'])
        return

    # Build extraction prompt based on document type
    fields_hint = _get_expected_fields_hint(doc.document_type)
    system = f"""You are an Indian legal document extractor. Extract key fields from the OCR text.
Document type: {doc.get_document_type_display()}
Expected fields: {fields_hint}

Output JSON: {{"extracted_fields": {{...}}, "summary": "1-2 line summary", "amounts_mentioned": [...]}}
If a field cannot be extracted, set it to null."""
    try:
        resp = provider.chat(
            system=system,
            user=f'OCR text (truncated to 5000 chars):\n{doc.ocr_text[:5000]}',
            temperature=0.1, json_mode=True,
        )
        if resp.success:
            try:
                data = json.loads(resp.text)
                doc.ai_extracted_fields = data.get('extracted_fields', {})
                doc.ai_summary = data.get('summary', '')
            except json.JSONDecodeError:
                doc.ai_summary = resp.text[:1000]
        doc.save(update_fields=['ai_extracted_fields', 'ai_summary'])
    except Exception as e:
        log.warning(f'AI extraction failed for doc {document_id}: {e}')


def _get_expected_fields_hint(document_type: str) -> str:
    hints = {
        'salary_slip': 'employee_name, employer_name, month, gross_salary, basic, hra, net_pay, pf_amount, esi_amount',
        'bank_statement': 'account_number, account_holder, bank_name, period_start, period_end, opening_balance, closing_balance, transactions_list',
        'appointment_letter': 'employee_name, employer_name, designation, date_of_joining, salary, notice_period_days',
        'termination_letter': 'employee_name, employer_name, termination_date, reason, notice_period_given, final_settlement_amount',
        'invoice': 'invoice_number, invoice_date, seller_name, buyer_name, total_amount, gst_amount, items_list',
        'insurance_policy': 'policy_number, insurer_name, insured_name, sum_insured, premium, start_date, end_date, coverage',
        'police_complaint': 'fir_number, complainant_name, accused_name, offense_date, sections_involved, police_station',
        'legal_notice': 'sender, recipient, date, subject, demand_amount, response_deadline',
    }
    return hints.get(document_type, 'any key fields visible in the document')


@shared_task
def ocr_pending_documents():
    """Batch: pick up all pending documents and queue OCR for each."""
    from apps.documents.models import Document
    pending = Document.objects.filter(ocr_status='pending')[:50]  # cap at 50 per run
    count = 0
    for doc in pending:
        ocr_document.delay(doc.id)
        count += 1
    log.info(f'ocr_pending_documents: queued {count} documents for OCR')
