"""
iCalendar (.ics) feed for appointments — sync to Google Calendar / Apple Calendar.

Endpoints:
- /api/appointments/ical/{token}/ — personal iCal feed for a user
- /api/appointments/case/{case_id}/ical/ — case-specific iCal
"""
import hashlib
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.conf import settings
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from apps.accounts.models import User
from apps.appointments.models import Appointment


def _datetime_to_ical(dt) -> str:
    """Convert datetime to iCal UTC format: YYYYMMDDTHHMMSSZ"""
    if dt.tzinfo:
        dt = dt.astimezone(timezone.utc)
    else:
        dt = timezone.make_aware(dt, timezone.utc)
    return dt.strftime('%Y%m%dT%H%M%SZ')


def _appointment_to_vevent(appt, user_name='') -> str:
    """Build a VEVENT block for an appointment."""
    now = _datetime_to_ical(timezone.now())
    start = _datetime_to_ical(appt.scheduled_at)
    # Compute end time
    from datetime import timedelta
    end_dt = appt.scheduled_at + timedelta(minutes=appt.duration_minutes)
    end = _datetime_to_ical(end_dt)
    # UID: stable per appointment
    uid = f'claimbridge-appt-{appt.id}@claimbridge.in'
    summary = appt.title
    if appt.case:
        summary = f'[{appt.case.case_id}] {summary}'
    description = appt.notes or ''
    if appt.case:
        description += f'\nCase: {appt.case.case_id} — {appt.case.title}'
    description += f'\nType: {appt.get_appointment_type_display()}'
    if appt.authority:
        description += f'\nAuthority: {appt.authority}'
    description = description.replace('\\', '\\\\').replace('\n', '\\n').replace(',', '\\,')
    location = appt.location.replace(',', '\\,') if appt.location else ''
    return (
        f'BEGIN:VEVENT\n'
        f'UID:{uid}\n'
        f'DTSTAMP:{now}\n'
        f'DTSTART:{start}\n'
        f'DTEND:{end}\n'
        f'SUMMARY:{summary}\n'
        f'DESCRIPTION:{description}\n'
        f'LOCATION:{location}\n'
        f'STATUS:{"CONFIRMED" if not appt.is_completed else "CANCELLED"}\n'
        f'ORGANIZER;CN=ClaimBridge:mailto:noreply@claimbridge.in\n'
        f'END:VEVENT\n'
    )


def generate_user_ical(user: User) -> str:
    """Generate iCal feed for a user's appointments."""
    appts = (
        Appointment.objects
        .filter(attendees=user, is_completed=False)
        .order_by('scheduled_at')
    )
    lines = [
        'BEGIN:VCALENDAR',
        'VERSION:2.0',
        'PRODID:-//ClaimBridge//Appointments//EN',
        'CALSCALE:GREGORIAN',
        'METHOD:PUBLISH',
        f'X-WR-CALNAME:ClaimBridge Appointments',
        f'X-WR-TIMEZONE:Asia/Kolkata',
    ]
    for appt in appts:
        lines.append(_appointment_to_vevent(appt, user.full_name))
    lines.append('END:VCALENDAR')
    return '\r\n'.join(lines) + '\r\n'


def generate_case_ical(case) -> str:
    """Generate iCal feed for a specific case's appointments."""
    appts = case.appointments.all().order_by('scheduled_at')
    lines = [
        'BEGIN:VCALENDAR',
        'VERSION:2.0',
        'PRODID:-//ClaimBridge//CaseAppointments//EN',
        f'X-WR-CALNAME:Case {case.case_id}',
    ]
    for appt in appts:
        lines.append(_appointment_to_vevent(appt))
    lines.append('END:VCALENDAR')
    return '\r\n'.join(lines) + '\r\n'


def ical_feed_view(request, token):
    """Public iCal feed — token is derived from user ID + SECRET_KEY hash.
    Allows calendar apps to subscribe without auth."""
    # Validate token
    expected = hashlib.sha256(f'{settings.SECRET_KEY}'.encode()).hexdigest()[:16]
    # token format: {user_id}-{hash}
    try:
        user_id_str, hash_part = token.split('-', 1)
        user_id = int(user_id_str)
    except (ValueError, AttributeError):
        return HttpResponse('Invalid token', status=400)
    user_hash = hashlib.sha256(f'{settings.SECRET_KEY}-user-{user_id}'.encode()).hexdigest()[:16]
    if hash_part != user_hash:
        return HttpResponse('Invalid token', status=403)
    try:
        user = User.objects.get(id=user_id, is_active=True)
    except User.DoesNotExist:
        return HttpResponse('User not found', status=404)
    ical = generate_user_ical(user)
    resp = HttpResponse(ical, content_type='text/calendar; charset=utf-8')
    resp['Content-Disposition'] = f'attachment; filename="claimbridge-{user_id}.ics"'
    resp['Cache-Control'] = 'no-cache'
    return resp


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_ical_url(request):
    """GET /api/appointments/ical/me/ — returns the iCal subscription URL for the user."""
    user_id = request.user.id
    user_hash = hashlib.sha256(f'{settings.SECRET_KEY}-user-{user_id}'.encode()).hexdigest()[:16]
    token = f'{user_id}-{user_hash}'
    url = request.build_absolute_uri(f'/api/appointments/ical/{token}/')
    return Response({
        'ical_url': url,
        'instructions': 'Add this URL to Google Calendar (Settings → Add calendar → From URL) or Apple Calendar (File → New Calendar Subscription).',
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def case_ical_view(request, case_id):
    """GET /api/appointments/case/{case_id}/ical/ — returns iCal for a specific case."""
    from apps.cases.models import Case
    case = get_object_or_404(Case, id=case_id)
    # Check access
    if request.user.role == 'customer' and case.customer.user_id != request.user.id:
        return Response({'detail': 'Not your case'}, status=403)
    ical = generate_case_ical(case)
    resp = HttpResponse(ical, content_type='text/calendar; charset=utf-8')
    resp['Content-Disposition'] = f'attachment; filename="case-{case.case_id}.ics"'
    return resp
