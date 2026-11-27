"""
Chat app — Two-way in-app chat between customer and case manager.

Models:
- ChatThread: one per Case (customer + case_manager)
- ChatMessage: individual messages
- ChatAttachment: file attachments per message
- ChatReadReceipt: tracks read state per participant

Real-time delivery: WebSocket consumer (channels) OR polling endpoint.
Includes both — polling endpoint is always available; WebSocket is optional.
"""
from django.db import models
from django.utils import timezone


class ChatThread(models.Model):
    """One chat thread per case between customer and case-manager (+ advocate if engaged)."""
    case = models.OneToOneField('cases.Case', on_delete=models.CASCADE, related_name='chat_thread')
    customer = models.ForeignKey('customers.Customer', on_delete=models.CASCADE,
                                  related_name='chat_threads')
    case_manager = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                                      null=True, blank=True, related_name='managed_chat_threads')
    advocate = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                                  null=True, blank=True, related_name='advocate_chat_threads')
    is_active = models.BooleanField(default=True)
    last_message_at = models.DateTimeField(null=True, blank=True, db_index=True)
    customer_unread_count = models.PositiveIntegerField(default=0)
    staff_unread_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'chat_thread'
        ordering = ['-last_message_at']
        indexes = [models.Index(fields=['case', 'is_active'])]

    def __str__(self):
        return f'Chat for {self.case.case_id}'

    def touch(self):
        """Update last_message_at after a new message."""
        self.last_message_at = timezone.now()
        self.save(update_fields=['last_message_at'])


class ChatMessage(models.Model):
    """A single chat message in a thread."""
    thread = models.ForeignKey(ChatThread, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                                null=True, blank=True, related_name='chat_messages_sent')
    sender_role = models.CharField(max_length=20,
        choices=[('customer', 'Customer'), ('case_manager', 'Case Manager'),
                 ('advocate', 'Advocate'), ('support', 'Customer Support'),
                 ('system', 'System')])
    body = models.TextField()
    message_type = models.CharField(max_length=20, default='text',
        choices=[('text', 'Text'), ('image', 'Image'), ('file', 'File'),
                 ('voice', 'Voice Note'), ('system', 'System Notification')])
    attachments = models.ManyToManyField('documents.Document', blank=True, related_name='chat_messages')
    reply_to = models.ForeignKey('self', on_delete=models.SET_NULL,
                                  null=True, blank=True, related_name='replies')
    is_edited = models.BooleanField(default=False)
    edited_at = models.DateTimeField(null=True, blank=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    ai_generated = models.BooleanField(default=False,
        help_text='If True, message was drafted by AI and needs human review before sending')
    ai_reviewed_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL,
                                        null=True, blank=True,
                                        related_name='reviewed_ai_messages')
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = 'chat_message'
        ordering = ['created_at']
        indexes = [models.Index(fields=['thread', 'created_at'])]


class ChatReadReceipt(models.Model):
    """Tracks which messages a user has read."""
    thread = models.ForeignKey(ChatThread, on_delete=models.CASCADE, related_name='read_receipts')
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE,
                              related_name='chat_read_receipts')
    last_read_message = models.ForeignKey(ChatMessage, on_delete=models.SET_NULL,
                                           null=True, blank=True,
                                           related_name='read_by')
    last_read_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'chat_read_receipt'
        unique_together = [('thread', 'user')]


class ChatTypingIndicator(models.Model):
    """Ephemeral — who is currently typing in a thread."""
    thread = models.ForeignKey(ChatThread, on_delete=models.CASCADE, related_name='typing')
    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE,
                              related_name='chat_typing')
    is_typing = models.BooleanField(default=False)
    last_ping_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'chat_typing'
        unique_together = [('thread', 'user')]
