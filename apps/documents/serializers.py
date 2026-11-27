"""Document serializers + API."""
import hashlib
import os
from rest_framework import serializers, viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.http import FileResponse, Http404
from django.utils import timezone
from apps.accounts.permissions import IsOwnerOrStaff, IsStaff
from apps.accounts.models import Role, STAFF_ROLES
from apps.tenants.middleware import get_current_tenant
from .models import Document, DocumentAccessLog, DocumentType


class DocumentSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source='uploaded_by.full_name', read_only=True, default='')
    case_id = serializers.CharField(source='case.case_id', read_only=True, default='')
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = [
            'id', 'tenant', 'case', 'case_id', 'customer', 'document_type',
            'title', 'description', 'file_url', 'file_size', 'mime_type',
            'file_extension', 'sensitivity', 'version', 'verification_status',
            'verified_by', 'verified_at', 'expires_at', 'is_expired',
            'uploaded_by', 'uploaded_by_name', 'ocr_status', 'ai_summary',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['file_size', 'mime_type', 'file_extension', 'checksum_sha256',
                            'version', 'verified_by', 'verified_at', 'ocr_status',
                            'ai_summary', 'ocr_text', 'ocr_data', 'ai_extracted_fields',
                            'created_at', 'updated_at', 'tenant']

    def get_file_url(self, obj):
        request = self.context.get('request')
        if obj.file and hasattr(obj.file, 'url'):
            url = obj.file.url
            return request.build_absolute_uri(url) if request else url
        return None


class DocumentUploadSerializer(serializers.ModelSerializer):
    file = serializers.FileField()

    class Meta:
        model = Document
        fields = ['case', 'customer', 'document_type', 'title', 'description',
                  'file', 'sensitivity', 'expires_at']

    def create(self, validated):
        request = self.context['request']
        f = validated.pop('file')
        tenant = get_current_tenant()
        case = validated.get('case')
        customer = validated.get('customer') or (case.customer if case else None)
        # Compute file metadata
        f.seek(0)
        data = f.read()
        checksum = hashlib.sha256(data).hexdigest()
        f.seek(0)
        file_size = len(data)
        ext = os.path.splitext(f.name)[1].lower().lstrip('.')
        doc = Document.objects.create(
            tenant=tenant, case=case, customer=customer,
            uploaded_by=request.user,
            file=f, file_size=file_size,
            mime_type=getattr(f, 'content_type', '') or 'application/octet-stream',
            file_extension=ext, checksum_sha256=checksum,
            **validated,
        )
        return doc


class DocumentViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrStaff]
    owner_field = 'customer'
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filterset_fields = ['case', 'document_type', 'verification_status', 'sensitivity']
    search_fields = ['title', 'description']

    def get_queryset(self):
        user = self.request.user
        tenant = get_current_tenant()
        qs = Document.objects.select_related('case', 'customer', 'uploaded_by')
        if user.role == Role.CUSTOMER:
            return qs.filter(customer__user=user)
        if user.role in STAFF_ROLES and tenant:
            return qs.filter(tenant=tenant)
        if user.role == Role.ADVOCATE:
            return qs.filter(case__advocate_authorisations__advocate__user=user).distinct()
        return qs.none()

    def create(self, request, *args, **kwargs):
        serializer = DocumentUploadSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        doc = serializer.save()
        return Response(DocumentSerializer(doc, context={'request': request}).data,
                        status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        doc = self.get_object()
        # Audit log
        DocumentAccessLog.objects.create(
            document=doc, user=request.user, action='download',
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            purpose=request.query_params.get('purpose', ''),
        )
        if not doc.file:
            raise Http404('File not found')
        file_handle = doc.file.open('rb')
        response = FileResponse(file_handle, content_type=doc.mime_type or 'application/octet-stream')
        response['Content-Disposition'] = f'attachment; filename="{doc.title}{doc.file_extension and "." + doc.file_extension or ""}"'
        return response

    @action(detail=True, methods=['post'])
    def verify(self, request, pk=None):
        doc = self.get_object()
        new_status = request.data.get('verification_status', 'verified')
        doc.verification_status = new_status
        if new_status == 'verified':
            doc.verified_at = timezone.now()
            doc.verified_by = request.user.employee
        doc.save()
        return Response(DocumentSerializer(doc, context={'request': request}).data)


class DocumentTypeViewSet(viewsets.ViewSet):
    """List of allowed document types — for customer app dropdowns."""
    permission_classes = [IsAuthenticated]

    def list(self, request):
        types = [{'value': t.value, 'label': t.label} for t in DocumentType]
        return Response(types)
