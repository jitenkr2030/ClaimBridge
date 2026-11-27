"""
Workflows app — Configurable case workflows per service category.

A Workflow defines ordered steps + expected duration for each CaseStatus.
A WorkflowStep links a status to expected actions, responsible role,
and SLA hours. CaseTask records are spawned from WorkflowStep templates.
"""
from django.db import models
from django.utils import timezone


class Workflow(models.Model):
    """Workflow template for a ServiceCategory."""
    name = models.CharField(max_length=120)
    tenant = models.ForeignKey('tenants.Tenant', on_delete=models.CASCADE,
                                related_name='workflows', null=True, blank=True,
                                help_text='Null = global default for this service_category')
    service_category = models.ForeignKey('services.ServiceCategory', on_delete=models.CASCADE,
                                          related_name='workflows')
    is_default = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    version = models.CharField(max_length=20, default='1.0')
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'workflows_workflow'
        ordering = ['service_category', 'name']
        unique_together = [('tenant', 'service_category', 'version')]


class WorkflowStep(models.Model):
    """A step in a workflow — corresponds to a CaseStatus."""
    workflow = models.ForeignKey(Workflow, on_delete=models.CASCADE, related_name='steps')
    order = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=40, choices=[
        # Mirror of CaseStatus — duplicated to avoid circular import
        ('new_enquiry', 'New Enquiry'),
        ('customer_verification', 'Customer Verification'),
        ('case_investigation', 'Case Investigation'),
        ('eligibility_assessment', 'Eligibility Assessment'),
        ('service_agreement', 'Service Agreement'),
        ('documents_collected', 'Documents Collected'),
        ('case_preparation', 'Case Preparation'),
        ('complaint_submitted', 'Complaint / Representation Submitted'),
        ('authority_response_pending', 'Authority Response Pending'),
        ('follow_up', 'Follow-up & Escalation'),
        ('settled', 'Settled'),
        ('recovered', 'Recovered'),
        ('closed', 'Case Closed'),
    ])
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    responsible_role = models.CharField(max_length=40, blank=True,
        help_text='Role expected to complete this step')
    sla_hours = models.PositiveIntegerField(default=72,
        help_text='Expected time to complete this step once entered')
    auto_assign_to_case_manager = models.BooleanField(default=True)
    is_required = models.BooleanField(default=True)
    actions = models.JSONField(default=list, blank=True,
        help_text='List of action templates: [{type:"task", title:"..."}]')

    class Meta:
        db_table = 'workflows_step'
        ordering = ['order']
        unique_together = [('workflow', 'order')]


class CaseWorkflowInstance(models.Model):
    """Workflow instance attached to a specific case."""
    case = models.OneToOneField('cases.Case', on_delete=models.CASCADE,
                                 related_name='workflow_instance')
    workflow = models.ForeignKey(Workflow, on_delete=models.PROTECT,
                                  related_name='instances')
    current_step = models.ForeignKey(WorkflowStep, on_delete=models.SET_NULL,
                                      null=True, blank=True,
                                      related_name='active_instances')
    started_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'workflows_case_instance'
