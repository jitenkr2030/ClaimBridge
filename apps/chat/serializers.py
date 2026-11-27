"""Chat serializers + API. Polling-based; WebSocket optional via Django Channels."""
from rest_framework import serializers, viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db import transaction
from django.utils import timezone
from apps.accounts.permissions import IsOwnerOrStaff, IsStaff
from apps.tenants.middleware import get_current_tenant
from .models import ChatThread, ChatMessage, ChatReadReceipt


class ChatMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.full_name', read_only=True, default='System')
    class Meta:
        model = ChatMessage
        fields = ['id', 'thread', 'sender', 'sender_name', 'sender_role', 'body',
                  'message_type', 'reply_to', 'is_edited', 'edited_at', 'ai_generated',
                  'ai_reviewed_by', 'created_at']
        read_only_fields = ['sender', 'sender_role', 'is_edited', 'edited_at',
                            'ai_reviewed_by', 'created_at']


class ChatThreadSerializer(serializers.ModelSerializer):
    case_id = serializers.CharField(source='case.case_id', read_only=True)
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    case_manager_name = serializers.CharField(source='case_manager.full_name', read_only=True, default='')
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = ChatThread
        fields = ['id', 'case', 'case_id', 'customer', 'customer_name',
                  'case_manager', 'case_manager_name', 'advocate',
                  'is_active', 'last_message_at', 'customer_unread_count',
                  'staff_unread_count', 'created_at', 'last_message']

    def get_last_message(self, obj):
        last = obj.messages.order_by('-created_at').first()
        if not last:
            return None
        return {
            'id': last.id,
            'body': last.body[:200],
            'sender_role': last.sender_role,
            'created_at': last.created_at.isoformat(),
        }


class ChatMessageCreateSerializer(serializers.Serializer):
    body = serializers.CharField()
    thread = serializers.IntegerField()
    message_type = serializers.CharField(default='text')
    reply_to = serializers.IntegerField(required=False)


class ChatThreadViewSet(viewsets.ModelViewSet):
    """Chat threads — customer sees own; staff sees tenant-scoped."""
    serializer_class = ChatThreadSerializer
    permission_classes = [IsAuthenticated]
    queryset = ChatThread.objects.all()
    filterset_fields = ['case', 'is_active']

    def get_queryset(self):
        from apps.accounts.models import Role, STAFF_ROLES
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(customer__user=user)
        tenant = get_current_tenant()
        if tenant and user.role in STAFF_ROLES:
            return self.queryset.filter(case__tenant=tenant)
        return self.queryset.none()

    @action(detail=True, methods=['get'])
    def messages(self, request, pk=None):
        """GET /api/chat/threads/{id}/messages/?after=<msg_id>"""
        thread = self.get_object()
        after_id = request.query_params.get('after', 0)
        msgs = thread.messages.filter(id__gt=after_id, is_deleted=False).order_by('created_at')
        # Mark as read for the requester
        if request.user.is_authenticated:
            self._mark_read(thread, request.user, msgs.last())
        return Response(ChatMessageSerializer(msgs, many=True).data)

    @action(detail=True, methods=['post'])
    def send(self, request, pk=None):
        """POST /api/chat/threads/{id}/send {body, message_type?, reply_to?}"""
        thread = self.get_object()
        body = request.data.get('body', '').strip()
        if not body:
            return Response({'detail': 'body is required'}, status=400)
        # Determine sender_role
        from apps.accounts.models import Role
        role_map = {
            Role.CUSTOMER: 'customer',
            Role.CASE_MANAGER: 'case_manager',
            Role.ADVOCATE: 'advocate',
            Role.CUSTOMER_SUPPORT: 'support',
        }
        sender_role = role_map.get(request.user.role, 'support')
        msg = ChatMessage.objects.create(
            thread=thread,
            sender=request.user,
            sender_role=sender_role,
            body=body,
            message_type=request.data.get('message_type', 'text'),
            reply_to_id=request.data.get('reply_to'),
        )
        thread.touch()
        # Increment unread for the other side
        if sender_role == 'customer':
            thread.staff_unread_count = (thread.staff_unread_count or 0) + 1
        else:
            thread.customer_unread_count = (thread.customer_unread_count or 0) + 1
        thread.save(update_fields=['staff_unread_count', 'customer_unread_count'])
        # Log as case activity + communication
        from apps.cases.models import CaseCommunication
        CaseCommunication.objects.create(
            case=thread.case, direction='outgoing' if sender_role != 'customer' else 'incoming',
            channel='in_app', counterparty=request.user.full_name,
            subject=f'Chat on case {thread.case.case_id}',
            body=body, handled_by=getattr(request.user, 'employee', None),
        )
        return Response(ChatMessageSerializer(msg).data, status=201)

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        thread = self.get_object()
        last_msg = thread.messages.order_by('-created_at').first()
        self._mark_read(thread, request.user, last_msg)
        # Reset unread count for requester
        if request.user.role == 'customer':
            thread.customer_unread_count = 0
        else:
            thread.staff_unread_count = 0
        thread.save()
        return Response({'detail': 'marked read'})

    def _mark_read(self, thread, user, last_msg):
        if not last_msg:
            return
        receipt, _ = ChatReadReceipt.objects.get_or_create(thread=thread, user=user)
        receipt.last_read_message = last_msg
        receipt.last_read_at = timezone.now()
        receipt.save()


class ChatMessageViewSet(viewsets.ModelViewSet):
    serializer_class = ChatMessageSerializer
    permission_classes = [IsAuthenticated]
    queryset = ChatMessage.objects.all()

    def get_queryset(self):
        from apps.accounts.models import Role, STAFF_ROLES
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(thread__customer__user=user)
        tenant = get_current_tenant()
        if tenant and user.role in STAFF_ROLES:
            return self.queryset.filter(thread__case__tenant=tenant)
        return self.queryset.none()

    @action(detail=True, methods=['post'])
    def edit(self, request, pk=None):
        msg = self.get_object()
        if msg.sender_id != request.user.id:
            return Response({'detail': 'Cannot edit others messages'}, status=403)
        msg.body = request.data.get('body', msg.body)
        msg.is_edited = True
        msg.edited_at = timezone.now()
        msg.save()
        return Response(ChatMessageSerializer(msg).data)

    @action(detail=True, methods=['post'])
    def delete(self, request, pk=None):
        msg = self.get_object()
        if msg.sender_id != request.user.id and request.user.role not in ('super_admin', 'branch_manager'):
            return Response({'detail': 'Cannot delete'}, status=403)
        msg.is_deleted = True
        msg.deleted_at = timezone.now()
        msg.body = '[message deleted]'
        msg.save()
        return Response({'detail': 'deleted'})
