"""Seed initial data: default tenant, service categories, knowledge articles, FAQ templates."""
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.tenants.models import Tenant
from apps.services.models import ServiceCategory, DIVISIONS_SEED
from apps.notifications.models import NotificationTemplate
from apps.communications.models import CommunicationTemplate
from apps.integrations.models import GovernmentAuthority
from apps.support.models import FaqArticle
from apps.ai.models import KnowledgeArticle


class Command(BaseCommand):
    help = 'Seed ClaimBridge initial data: default tenant, 10 service divisions, notification templates.'

    @transaction.atomic
    def handle(self, *args, **options):
        # 1. Default tenant (ClaimBridge HQ)
        tenant, created = Tenant.objects.get_or_create(
            slug='claimbridge-hq',
            defaults={
                'name': 'ClaimBridge HQ',
                'legal_name': 'ClaimBridge Recovery Services Pvt. Ltd.',
                'status': 'active',
                'plan': 'hq',
                'is_internal': True,
                'primary_contact_email': 'support@claimbridge.in',
                'primary_contact_phone': '+918000000000',
                'support_email': 'support@claimbridge.in',
                'support_phone': '1800-XXX-XXXX',
            },
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created tenant: {tenant.name}'))
        else:
            self.stdout.write(f'Tenant exists: {tenant.name}')

        # 2. Service categories (10 divisions)
        for seed in DIVISIONS_SEED:
            obj, created = ServiceCategory.objects.update_or_create(
                slug=seed['slug'],
                defaults={
                    'name': seed['name'],
                    'division_number': seed['division_number'],
                    'app_name': seed['app_name'],
                    'icon': seed.get('icon', ''),
                    'color': seed.get('color', '#1F4E79'),
                    'priority': seed['priority'],
                    'is_flagship': seed.get('is_flagship', False),
                    'description': seed['description'],
                    'default_fixed_fee': seed.get('default_fixed_fee', '1000.00'),
                    'default_consultation_fee': seed.get('default_consultation_fee', '400.00'),
                    'is_active': True,
                },
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'  + Category {obj.division_number:02d}: {obj.name}'))

        # 3. Notification templates (DLT placeholders)
        notif_templates = [
            ('otp', 'sms', 'OTP', 'Your ClaimBridge OTP is {otp}. Valid for 5 minutes. Do not share.', 'DLT_OTP_001'),
            ('payment_success', 'sms', 'Payment Success', 'Dear customer, ₹{amount} received against {invoice}. Payment ID: {payment_id}. Thank you. — ClaimBridge', 'DLT_PAY_OK'),
            ('case_status_update', 'sms', 'Case Update', 'Your case {case_id} status updated: {status}. View at claimbridge.in — ClaimBridge', 'DLT_CASE_UPD'),
            ('doc_ready', 'whatsapp', 'Document Ready', 'Your document {doc_title} is ready for {case_id}.', 'WA_DOC_READY'),
            ('callback_scheduled', 'sms', 'Callback Scheduled', 'Our team will call you at {scheduled_time}. — ClaimBridge', 'DLT_CB_SCHED'),
            ('welcome', 'email', 'Welcome to ClaimBridge', 'Welcome to ClaimBridge, {name}! Your account is set up.', ''),
            ('invoice_issued', 'email', 'Invoice {invoice_number}', 'Dear {name}, Invoice {invoice_number} for ₹{amount} has been issued. Due by {due_date}.', ''),
        ]
        for code, channel, name, body, dlt in notif_templates:
            NotificationTemplate.objects.get_or_create(
                code=code, channel=channel,
                defaults={'name': name, 'body_template': body, 'dlt_template_id': dlt},
            )

        # 4. Communication templates
        comm_templates = [
            ('employer_demand_notice', 'demand_notice', 'Demand Notice — Unpaid Salary',
             'To: {employer_name}\nFrom: {customer_name}\nRe: Unpaid salary for period {period}\nAmount: ₹{amount}\n\nPlease pay within 7 days.'),
            ('bank_grievance', 'grievance_letter', 'Bank Grievance — Lien/Freeze',
             'To: {bank_name} Nodal Officer\nFrom: {customer_name}\nAccount: {account_number}\nRe: Unjustified lien/freeze of ₹{amount}\n\nRequesting release within RBI prescribed timeline.'),
            ('labour_complaint', 'labour_complaint', 'Labour Department Complaint',
             'To: Labour Commissioner, {jurisdiction}\nComplainant: {customer_name}\nRespondent: {employer_name}\nClaim: ₹{amount}\nGrounds: {grounds}'),
        ]
        for code, ttype, name, body in comm_templates:
            CommunicationTemplate.objects.get_or_create(
                code=code,
                defaults={'name': name, 'template_type': ttype, 'body_template': body},
            )

        # 5. Government authorities directory
        authorities = [
            ('SAMADHAN 2.0', 'samadhan', 'labour', 'india', 'https://apps.labour.gov.in/state-samadhan/',
             'Online portal for filing wage, overtime, bonus and other labour claims.'),
            ('EPFO Grievance', 'epfo', 'pension', 'india', 'https://epfigms.gov.in/',
             'Provident Fund grievance management system.'),
            ('ESIC', 'esi', 'labour', 'india', 'https://www.esic.gov.in/',
             'Employees State Insurance Corporation grievance portal.'),
            ('RBI CMS', 'rbi-cms', 'banking', 'india', 'https://cms.rbi.org.in/',
             'Reserve Bank of India Complaint Management System.'),
            ('National Cyber Crime Portal', 'ncrp', 'cybercrime', 'india', 'https://cybercrime.gov.in/',
             'NCRP for reporting cybercrime and filing grievances.'),
            ('National Consumer Helpline', 'nch', 'consumer', 'india', 'https://consumerhelpline.gov.in/',
             'Consumer grievance redressal portal.'),
            ('Bima Bharosa (IRDAI)', 'bima-bharosa', 'insurance', 'india', 'https://bimabharosa.irdai.gov.in/',
             'IRDAI insurance grievance portal.'),
            ('CPGRAMS', 'cpgrams', 'public', 'india', 'https://pgportal.gov.in/',
             'Centralized Public Grievance Redress and Monitoring System.'),
            ('RERA (Maharashtra)', 'maha-rera', 'rera', 'maharashtra', 'https://maharera.maharashtra.gov.in/',
             'Maharashtra Real Estate Regulatory Authority.'),
        ]
        for name, slug, cat, jur, url, desc in authorities:
            GovernmentAuthority.objects.get_or_create(
                slug=slug,
                defaults={
                    'name': name, 'category': cat, 'jurisdiction': jur,
                    'official_url': url, 'description': desc,
                    'typical_response_days': 30,
                },
            )

        # 6. Knowledge articles (a few seed entries)
        knowledge = [
            ('Payment of Gratuity Act 1972 — Sec 4', 'gratuity-act-1972-sec-4', 'law',
             'india', 'Gratuity = last drawn (basic + DA) × (15/26) × years of service. Eligibility: 5+ years continuous service (or 4 years + 240 days). Statutory cap: ₹20 lakh.', 'Payment of Gratuity Act 1972'),
            ('Factories Act 1948 — Sec 59 (Overtime)', 'factories-act-1948-sec-59', 'law',
             'india', 'Where a worker works in a factory for more than 9 hours in any day or more than 48 hours in any week, he shall be entitled to receive wages for overtime at the rate of twice his ordinary rate of wages.', 'Factories Act 1948'),
            ('Payment of Wages Act 1936', 'payment-of-wages-act-1936', 'law',
             'india', 'Governs timely payment of wages. Wages must be paid before the expiry of the 7th day after the wage period in establishments with <1000 employees.', 'Payment of Wages Act 1936'),
            ('Industrial Disputes Act 1947 — Sec 19 (Notice)', 'industrial-disputes-1947-sec-19', 'law',
             'india', 'Notice period for termination: 1 month notice + 15 days wages per year of service as retrenchment compensation.', 'Industrial Disputes Act 1947'),
            ('MHA SOP for Bank Lien Resolution — 2 Jan 2026', 'mha-sop-bank-lien-2026', 'procedure',
             'india', 'Standard Operating Procedure for release of frozen bank accounts after cybercrime investigation. Identifies the actual issuing authority (not I4C) and grievance redressal timeline.', 'Ministry of Home Affairs, 2 January 2026'),
        ]
        for title, slug, cat, jur, content, source in knowledge:
            KnowledgeArticle.objects.get_or_create(
                slug=slug,
                defaults={
                    'title': title, 'category': cat, 'jurisdiction': jur,
                    'content': content, 'source': source, 'source_verified': True,
                },
            )

        # 7. FAQ articles
        faqs = [
            ('How do I submit a case?', 'how-to-submit', 'general', 'Register with your mobile number via OTP. Click "Submit a Case" and fill the form. Upload supporting documents.'),
            ('What documents do I need?', 'what-documents', 'general', 'KYC (PAN, Aadhaar last-4), and case-specific documents like salary slips, bank statements, invoices, agreements.'),
            ('How long does recovery take?', 'recovery-time', 'general', 'It varies — some cases resolve in 30 days, others may take 6+ months. Complex litigation can take years. We provide realistic estimates per case.'),
            ('Are advocate fees included?', 'advocate-fees', 'general', 'No. ClaimBridge service fees and advocate professional fees are billed separately per Bar Council Rule 20.'),
            ('Do you guarantee recovery?', 'guarantee', 'general', 'No. We commit to professional case-handling standards. We do not guarantee outcomes determined by external authorities, courts, or counter-parties.'),
            ('What is the DPDP Act?', 'dpdp-act', 'privacy', 'The Digital Personal Data Protection Act, 2023 governs how we handle your personal data. You have rights to access, correction, deletion, and withdrawal of consent.'),
        ]
        for q, slug, cat, a in faqs:
            FaqArticle.objects.get_or_create(
                slug=slug,
                defaults={'question': q, 'category': cat, 'answer': a, 'is_published': True},
            )

        self.stdout.write(self.style.SUCCESS('✓ Seed complete. Default tenant, 10 service divisions, notification templates, authorities directory, knowledge articles, and FAQs loaded.'))
