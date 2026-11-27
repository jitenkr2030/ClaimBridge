from django.contrib import admin
from .models import ChatThread, ChatMessage, ChatReadReceipt, ChatTypingIndicator


@admin.register(ChatThread)
class ChatThreadAdmin(admin.ModelAdmin):
    list_display = ('case', 'customer', 'case_manager', 'is_active',
                    'customer_unread_count', 'staff_unread_count', 'last_message_at')
    list_filter = ('is_active',)


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ('thread', 'sender_role', 'sender', 'message_type', 'created_at', 'is_edited', 'is_deleted')
    list_filter = ('sender_role', 'message_type', 'is_edited', 'is_deleted')
    search_fields = ('body',)
