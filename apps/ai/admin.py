from django.contrib import admin
from .models import AIRequestLog, KnowledgeArticle


@admin.register(AIRequestLog)
class AIRequestLogAdmin(admin.ModelAdmin):
    list_display = ('feature', 'provider', 'model', 'success', 'human_reviewed',
                    'action_taken', 'input_tokens', 'output_tokens', 'created_at')
    list_filter = ('feature', 'provider', 'success', 'human_reviewed', 'tenant')
    readonly_fields = ('prompt', 'response', 'response_data', 'duration_ms',
                       'input_tokens', 'output_tokens', 'created_at')


@admin.register(KnowledgeArticle)
class KnowledgeArticleAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'jurisdiction', 'source_verified', 'is_active')
    list_filter = ('category', 'jurisdiction', 'is_active', 'source_verified')
    search_fields = ('title', 'content')
