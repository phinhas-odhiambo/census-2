import uuid
from unittest.mock import patch
from rest_framework.test import APIRequestFactory, force_authenticate
from apps.accounts.models import User
from apps.api.views import SyncView
from apps.households.models import Household

factory = APIRequestFactory()
user = User(id=uuid.uuid4(), phone='+254700000201', role='enumerator')
client_uuid = str(uuid.uuid4())
payload = {
    'device_id': 'device-01',
    'client_timestamp': '2026-08-16T12:00:00Z',
    'operations': [{
        'operation_id': 'op-001',
        'entity': 'household',
        'action': 'CREATE',
        'client_uuid': client_uuid,
        'version': 1,
        'data': {'housing_type': 'permanent', 'tenure': 'owned', 'income_bracket': 'medium'}
    }]
}
created = Household(id=uuid.uuid4(), household_code='HH-2026-000201', user=user, user_id=user.id, housing_type='permanent', tenure='owned', income_bracket='medium', submission_status='draft', client_uuid=client_uuid, version=1)

with patch('apps.api.views.Household.objects.filter') as filter_mock, patch('apps.api.views.Household.objects.create', return_value=created) as create_mock, patch('apps.api.views.AuditLog.write'):
    filter_mock.return_value.first.return_value = None
    request = factory.post('/api/v1/sync/', payload, format='json')
    force_authenticate(request, user=user)
    response = SyncView.as_view()(request)
    print('status', response.status_code)
    print('data', response.data)
