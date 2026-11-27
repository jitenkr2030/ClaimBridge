from django.contrib import admin
from .models import CommunicationTemplate, DraftCorrespondence


@admin.register(CommunicationTemplate)
class CommunicationTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'template_type', 'is_active')
    list_filter = ('template_type', 'is_active')


@admin.register(DraftCorrespondence)
class DraftCorrespondenceAdmin(admin.ModelAdmin):
    list_display = ('case', 'recipient', 'subject', 'status', 'ai_generated',
                    'created_at', 'sent_at')
    list_filter = ('status', 'ai_generated')
    search_fields = ('case__case_id', 'recipient', 'subject')
