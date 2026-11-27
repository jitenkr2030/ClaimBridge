"""Case serializers + API."""
from rest_framework import serializers, viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db import transaction, models
from django.utils import timezone
from apps.accounts.permissions import IsOwnerOrStaff, IsStaff
from apps.accounts.models import Role, STAFF_ROLES
from apps.tenants.middleware import get_current_tenant
from .models import (
    Case, CaseActivity, CaseTask, CaseCommunication, CaseStatus,
    CaseIntakeChecklist, CaseComment, CaseTransfer, CaseClosureReport,
)


class CaseActivitySerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source='actor.full_name', read_only=True, default='System')
    class Meta:
        model = CaseActivity
        fields = ['id', 'case', 'actor', 'actor_name', 'action', 'description',
                  'metadata', 'is_customer_visible', 'created_at']
        read_only_fields = ['actor', 'created_at']


class CaseTaskSerializer(serializers.ModelSerializer):
    assigned_to_name = serializers.CharField(source='assigned_to.user.full_name', read_only=True, default='')
    class Meta:
        model = CaseTask
        fields = ['id', 'case', 'assigned_to', 'assigned_to_name', 'title', 'description',
                  'due_at', 'completed_at', 'completed_by', 'is_overdue', 'is_escalated',
                  'priority', 'created_at']
        read_only_fields = ['is_overdue', 'created_at']


class CaseCommunicationSerializer(serializers.ModelSerializer):
    handled_by_name = serializers.CharField(source='handled_by.user.full_name', read_only=True, default='')
    class Meta:
        model = CaseCommunication
        fields = ['id', 'case', 'direction', 'channel', 'counterparty', 'subject',
                  'body', 'duration_seconds', 'handled_by', 'handled_by_name',
                  'attachments', 'created_at']
        read_only_fields = ['handled_by', 'created_at']


class CaseSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.full_name', read_only=True)
    service_category_name = serializers.CharField(source='service_category.name', read_only=True)
    service_subcategory_name = serializers.CharField(source='service_subcategory.name', read_only=True, default='')
    assigned_case_manager_name = serializers.CharField(source='assigned_case_manager.user.full_name', read_only=True, default='')
    branch_name = serializers.CharField(source='branch.name', read_only=True, default='')
    activities = CaseActivitySerializer(many=True, read_only=True)
    tasks = CaseTaskSerializer(many=True, read_only=True)

    class Meta:
        model = Case
        fields = [
            'id', 'case_id', 'tenant', 'customer', 'customer_name',
            'service_category', 'service_category_name',
            'service_subcategory', 'service_subcategory_name',
            'service_package',
            'title', 'description', 'status', 'priority',
            'claimed_amount', 'verified_amount', 'disputed_amount',
            'settled_amount', 'recovered_amount', 'outstanding_amount',
            'institution', 'institution_branch', 'institution_location', 'jurisdiction',
            'source', 'partner',
            'assigned_case_manager', 'assigned_case_manager_name',
            'assigned_investigation_officer', 'assigned_documentation_officer',
            'assigned_recovery_officer', 'assigned_advocate',
            'branch', 'branch_name',
            'ai_risk_score', 'ai_priority_score', 'ai_flags',
            'enquiry_date', 'registered_at', 'accepted_at', 'submitted_at',
            'resolved_at', 'closed_at', 'deadline_at',
            'is_escalated', 'escalation_level', 'is_stalled',
            'created_at', 'updated_at',
            'activities', 'tasks',
        ]
        read_only_fields = [
            'case_id', 'tenant', 'claimed_amount', 'verified_amount',
            'disputed_amount', 'settled_amount', 'recovered_amount', 'outstanding_amount',
            'registered_at', 'accepted_at', 'submitted_at', 'resolved_at', 'closed_at',
            'is_escalated', 'is_stalled', 'created_at', 'updated_at',
            'ai_risk_score', 'ai_priority_score', 'ai_flags',
        ]


class CaseCreateSerializer(serializers.ModelSerializer):
    """Customer-facing case creation — limited fields."""
    class Meta:
        model = Case
        fields = ['service_category', 'service_subcategory', 'title', 'description',
                  'claimed_amount', 'institution', 'institution_branch',
                  'institution_location', 'jurisdiction', 'priority']

    def create(self, validated):
        request = self.context['request']
        customer = request.user.customer_profile
        tenant = get_current_tenant() or customer.tenant
        case_id = Case.generate_case_id(tenant)
        case = Case.objects.create(
            case_id=case_id,
            tenant=tenant, customer=customer,
            status=CaseStatus.NEW_ENQUIRY,
            source='mobile' if request.META.get('HTTP_USER_AGENT', '').lower().find('okhttp') >= 0 else 'web',
            created_by=request.user,
            **validated,
        )
        case.add_activity(actor=request.user, action='case_created',
                           description=f'Case created via {case.source}.',
                           metadata={'case_id': case.case_id})
        return case


class CaseViewSet(viewsets.ModelViewSet):
    serializer_class = CaseSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]
    owner_field = 'customer'
    filterset_fields = ['status', 'priority', 'service_category', 'branch',
                        'assigned_case_manager', 'is_escalated']
    search_fields = ['case_id', 'title', 'customer__full_name', 'customer__phone',
                     'institution', 'institution_location']
    ordering_fields = ['created_at', 'deadline_at', 'priority', 'updated_at']

    def get_queryset(self):
        user = self.request.user
        tenant = get_current_tenant()
        qs = Case.objects.select_related(
            'customer', 'service_category', 'service_subcategory',
            'assigned_case_manager__user', 'branch',
        )
        if user.role == Role.CUSTOMER:
            return qs.filter(customer__user=user)
        if user.role in STAFF_ROLES:
            if tenant:
                qs = qs.filter(tenant=tenant)
            if user.role == Role.CASE_MANAGER:
                qs = qs.filter(assigned_case_manager=user.employee)
            return qs
        if user.role == Role.ADVOCATE:
            return qs.filter(assigned_advocate__user=user)
        if user.role == Role.PARTNER:
            return qs.filter(partner__user=user)
        return qs.none()

    def create(self, request, *args, **kwargs):
        # Customer-facing create path
        if request.user.role == Role.CUSTOMER:
            serializer = CaseCreateSerializer(data=request.data, context={'request': request})
            serializer.is_valid(raise_exception=True)
            case = serializer.save()
            return Response(CaseSerializer(case).data, status=status.HTTP_201_CREATED)
        return super().create(request, *args, **kwargs)

    @action(detail=True, methods=['post'])
    def transition(self, request, pk=None):
        """POST /api/cases/{pk}/transition {status, reason}"""
        case = self.get_object()
        new_status = request.data.get('status')
        reason = request.data.get('reason', '')
        if new_status not in dict(CaseStatus.choices):
            return Response({'detail': 'Invalid status.'}, status=400)
        try:
            case.transition_to(new_status, actor=request.user, reason=reason)
        except ValueError as e:
            return Response({'detail': str(e)}, status=400)
        return Response(CaseSerializer(case).data)

    @action(detail=True, methods=['get'])
    def timeline(self, request, pk=None):
        case = self.get_object()
        activities = case.activities.all()
        return Response(CaseActivitySerializer(activities, many=True).data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Aggregated case stats for the current user."""
        qs = self.get_queryset()
        from django.db.models import Count, Sum
        stats = qs.aggregate(
            total=Count('id'),
            open=Count('id', filter=models.Q(status__in=[
                CaseStatus.NEW_ENQUIRY, CaseStatus.CUSTOMER_VERIFICATION,
                CaseStatus.CASE_INVESTIGATION, CaseStatus.ELIGIBILITY_ASSESSMENT,
                CaseStatus.SERVICE_AGREEMENT, CaseStatus.DOCUMENTS_COLLECTED,
                CaseStatus.CASE_PREPARATION, CaseStatus.COMPLAINT_SUBMITTED,
                CaseStatus.AUTHORITY_RESPONSE_PENDING, CaseStatus.FOLLOW_UP,
            ])),
            resolved=Count('id', filter=models.Q(status__in=[
                CaseStatus.SETTLED, CaseStatus.RECOVERED, CaseStatus.CLOSED,
            ])),
            total_claimed=Sum('claimed_amount'),
            total_recovered=Sum('recovered_amount'),
        )
        return Response(stats)


class CaseActivityViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CaseActivitySerializer
    permission_classes = [IsAuthenticated]
    queryset = CaseActivity.objects.all()
    filterset_fields = ['case', 'action', 'is_customer_visible']


class CaseTaskViewSet(viewsets.ModelViewSet):
    serializer_class = CaseTaskSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = CaseTask.objects.all()
    filterset_fields = ['case', 'assigned_to', 'completed_at', 'is_overdue']

    def get_queryset(self):
        return self.queryset.filter(case__tenant=get_current_tenant())

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        task = self.get_object()
        task.completed_at = timezone.now()
        task.completed_by = request.user
        task.save()
        return Response(self.get_serializer(task).data)


class CaseCommunicationViewSet(viewsets.ModelViewSet):
    serializer_class = CaseCommunicationSerializer
    permission_classes = [IsAuthenticated]
    queryset = CaseCommunication.objects.all()
    filterset_fields = ['case', 'channel', 'direction']

    def get_queryset(self):
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(case__customer__user=user)
        return self.queryset.filter(case__tenant=get_current_tenant())


# ---------------------------------------------------------------------------
# P0: Intake checklist, comments, transfers, closure reports
# ---------------------------------------------------------------------------

class CaseIntakeChecklistSerializer(serializers.ModelSerializer):
    completion_percentage = serializers.ReadOnlyField()
    class Meta:
        model = CaseIntakeChecklist
        fields = '__all__'
        read_only_fields = ['completed_at', 'created_at', 'updated_at']


class CaseCommentSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.full_name', read_only=True, default='System')
    author_role = serializers.CharField(source='author.role', read_only=True, default='')
    replies = serializers.SerializerMethodField()

    class Meta:
        model = CaseComment
        fields = ['id', 'case', 'author', 'author_name', 'author_role', 'parent',
                  'body', 'is_customer_visible', 'is_pinned', 'mentions',
                  'edited_at', 'created_at', 'replies']
        read_only_fields = ['author', 'edited_at', 'created_at']

    def get_replies(self, obj):
        if obj.replies.exists():
            return CaseCommentSerializer(obj.replies.all(), many=True).data
        return []


class CaseTransferSerializer(serializers.ModelSerializer):
    from_employee_name = serializers.CharField(source='from_employee.user.full_name', read_only=True, default='')
    to_employee_name = serializers.CharField(source='to_employee.user.full_name', read_only=True, default='')
    class Meta:
        model = CaseTransfer
        fields = '__all__'
        read_only_fields = ['initiated_by', 'accepted_at', 'completed_at', 'created_at']


class CaseClosureReportSerializer(serializers.ModelSerializer):
    prepared_by_name = serializers.CharField(source='prepared_by.user.full_name', read_only=True, default='')
    approved_by_name = serializers.CharField(source='approved_by.user.full_name', read_only=True, default='')
    class Meta:
        model = CaseClosureReport
        fields = '__all__'
        read_only_fields = ['prepared_by', 'approved_by', 'approved_at',
                            'customer_notified_at', 'closed_at', 'created_at']


class CaseIntakeChecklistViewSet(viewsets.ModelViewSet):
    serializer_class = CaseIntakeChecklistSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = CaseIntakeChecklist.objects.all()
    filterset_fields = ['case']

    def get_queryset(self):
        return self.queryset.filter(case__tenant=get_current_tenant())

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        cl = self.get_object()
        cl.completed_at = timezone.now()
        cl.completed_by = request.user
        cl.save()
        return Response(self.get_serializer(cl).data)


class CaseCommentViewSet(viewsets.ModelViewSet):
    serializer_class = CaseCommentSerializer
    permission_classes = [IsAuthenticated]
    queryset = CaseComment.objects.all()
    filterset_fields = ['case', 'is_customer_visible', 'is_pinned']

    def get_queryset(self):
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(case__customer__user=user, is_customer_visible=True)
        return self.queryset.filter(case__tenant=get_current_tenant())

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    @action(detail=True, methods=['post'])
    def pin(self, request, pk=None):
        c = self.get_object()
        c.is_pinned = not c.is_pinned
        c.save()
        return Response(self.get_serializer(c).data)


class CaseTransferViewSet(viewsets.ModelViewSet):
    serializer_class = CaseTransferSerializer
    permission_classes = [IsAuthenticated, IsStaff]
    queryset = CaseTransfer.objects.all()
    filterset_fields = ['case', 'status', 'transfer_type']

    def get_queryset(self):
        return self.queryset.filter(case__tenant=get_current_tenant())

    def perform_create(self, serializer):
        transfer = serializer.save(initiated_by=self.request.user)
        # Auto-complete if same-tenant transfer
        transfer.status = 'auto_completed'
        transfer.completed_at = timezone.now()
        transfer.save()
        # Update the case assignment
        case = transfer.case
        case.assigned_case_manager = transfer.to_employee
        case.save(update_fields=['assigned_case_manager', 'updated_at'])
        case.add_activity(
            actor=self.request.user,
            action='case_transferred',
            description=f'Transferred from {transfer.from_employee.display_name if transfer.from_employee else "—"} to {transfer.to_employee.display_name}. Reason: {transfer.reason}',
        )

    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        t = self.get_object()
        t.status = 'accepted'
        t.accepted_at = timezone.now()
        t.completed_at = timezone.now()
        t.save()
        t.case.assigned_case_manager = t.to_employee
        t.case.save(update_fields=['assigned_case_manager'])
        return Response(self.get_serializer(t).data)


class CaseClosureReportViewSet(viewsets.ModelViewSet):
    serializer_class = CaseClosureReportSerializer
    permission_classes = [IsAuthenticated]
    queryset = CaseClosureReport.objects.all()
    filterset_fields = ['case', 'closure_type']

    def get_queryset(self):
        user = self.request.user
        if user.role == Role.CUSTOMER:
            return self.queryset.filter(case__customer__user=user)
        return self.queryset.filter(case__tenant=get_current_tenant())

    def perform_create(self, serializer):
        report = serializer.save(prepared_by=getattr(self.request.user, 'employee', None))
        # Mark case as CLOSED with closure activity
        case = report.case
        case.transition_to(CaseStatus.CLOSED, actor=self.request.user,
                            reason=f'Closure report: {report.get_closure_type_display()}')

    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        report = self.get_object()
        report.approved_by = getattr(request.user, 'employee', None)
        report.approved_at = timezone.now()
        report.save()
        return Response(self.get_serializer(report).data)

    @action(detail=True, methods=['post'])
    def notify_customer(self, request, pk=None):
        report = self.get_object()
        report.customer_notified_at = timezone.now()
        report.save()
        # Send notification
        from apps.notifications.dispatcher import NotificationDispatcher, NotificationPayload, NotificationChannel
        NotificationDispatcher.dispatch_async(
            channel=NotificationChannel.SMS,
            payload=NotificationPayload(
                to=report.case.customer.phone,
                template_id='case_closed',
                context={
                    'case_id': report.case.case_id,
                    'closure_type': report.get_closure_type_display(),
                },
                tenant_id=report.case.tenant_id,
                case_id=report.case.id,
                customer_id=report.case.customer_id,
            ),
        )
        return Response(self.get_serializer(report).data)
