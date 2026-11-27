from django.contrib import admin
from .models import Document, DocumentAccessLog


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'document_type', 'case', 'customer', 'tenant',
                    'sensitivity', 'verification_status', 'version', 'created_at')
    list_filter = ('document_type', 'sensitivity', 'verification_status', 'tenant')
    search_fields = ('title', 'case__case_id', 'customer__full_name')
    readonly_fields = ('file_size', 'mime_type', 'file_extension', 'checksum_sha256',
                       'ocr_text', 'ocr_data', 'ai_summary', 'ai_extracted_fields',
                       'version', 'created_at', 'updated_at')


@admin.register(DocumentAccessLog)
class DocumentAccessLogAdmin(admin.ModelAdmin):
    list_display = ('document', 'user', 'action', 'ip_address', 'created_at')
    list_filter = ('action',)
