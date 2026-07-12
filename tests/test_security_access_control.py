"""
Security regression tests for Custody.

These tests exist to pin down access-control bugs that were found in
a security review and fixed:

  1. AssetUpdateView had no admin check — any logged-in user could
     edit any asset.
  2. issue_asset / return_asset had no admin check — any logged-in
     user could issue/return any asset to/from anyone.
  3. scan_add_asset had no admin check — any logged-in user could
     create arbitrary asset records.
  4. generate_report had no admin check — any logged-in user could
     export the full inventory/assignment history.
  5. The REST API's AssetAssignmentViewSet allowed any authenticated
     user to create/return/delete ANY assignment (IDOR) with no
     ownership or role check.

Each test simulates the exact non-admin path that used to succeed
and asserts it is now blocked, plus a positive-path assertion that
the admin path still works.
"""
import pytest
from django.contrib.auth.models import User
from django.test import Client
from django.urls import reverse
from rest_framework.test import APIClient

from asset_management.models import Asset, AssetCategory, AssetAssignment


@pytest.fixture
def category(db):
    return AssetCategory.objects.create(name='Laptop')


@pytest.fixture
def admin_user(db):
    user = User.objects.create_user(username='admin1', password='pass12345')
    user.profile.role = 'ADMIN'
    user.profile.save()
    return user


@pytest.fixture
def tech_user(db):
    user = User.objects.create_user(username='tech1', password='pass12345')
    user.profile.role = 'TECH'
    user.profile.save()
    return user


@pytest.fixture
def other_tech_user(db):
    user = User.objects.create_user(username='tech2', password='pass12345')
    user.profile.role = 'TECH'
    user.profile.save()
    return user


@pytest.fixture
def asset(db, category, admin_user):
    return Asset.objects.create(
        asset_tag='CST-LAP-0001',
        name='Test Laptop',
        category=category,
        status='AVAILABLE',
        created_by=admin_user,
    )


@pytest.mark.django_db
class TestAssetUpdateViewRequiresAdmin:
    def test_technician_cannot_edit_asset(self, client, tech_user, asset):
        client.login(username='tech1', password='pass12345')
        url = reverse('asset_edit', kwargs={'pk': asset.pk})
        response = client.post(url, {
            'asset_tag': asset.asset_tag,
            'name': 'Hacked Name',
            'condition': 'GOOD',
            'status': 'AVAILABLE',
            'location': 'Main Server Room',
        })
        assert response.status_code == 403
        asset.refresh_from_db()
        assert asset.name == 'Test Laptop'

    def test_admin_can_edit_asset(self, client, admin_user, asset, category):
        client.login(username='admin1', password='pass12345')
        url = reverse('asset_edit', kwargs={'pk': asset.pk})
        response = client.post(url, {
            'asset_tag': asset.asset_tag,
            'name': 'Renamed By Admin',
            'category': category.pk,
            'condition': 'GOOD',
            'status': 'AVAILABLE',
            'location': 'Main Server Room',
        })
        assert response.status_code in (302, 200)
        asset.refresh_from_db()
        assert asset.name == 'Renamed By Admin'


@pytest.mark.django_db
class TestIssueReturnRequireAdmin:
    def test_technician_cannot_issue_asset(self, client, tech_user, other_tech_user, asset):
        client.login(username='tech1', password='pass12345')
        url = reverse('issue_asset', kwargs={'pk': asset.pk})
        response = client.post(url, {
            'assigned_to': other_tech_user.pk,
            'purpose': 'Field shoot',
            'condition_out': 'GOOD',
        })
        assert response.status_code == 302  # redirected away, permission denied
        asset.refresh_from_db()
        assert asset.status == 'AVAILABLE'

    def test_technician_can_return_own_asset(self, client, admin_user, tech_user, asset):
        """PERMISSION MODEL FIX: a technician must be able to return
        equipment currently assigned to them - this is routine
        self-service, not the vulnerability. Only returning someone
        ELSE's assignment (tested below) should be blocked."""
        assignment = AssetAssignment.objects.create(
            asset=asset,
            assigned_to=tech_user,
            assigned_by=admin_user,
            purpose='Field shoot',
        )
        asset.status = 'ASSIGNED'
        asset.assigned_to = tech_user
        asset.save()

        client.login(username='tech1', password='pass12345')
        url = reverse('return_asset', kwargs={'assignment_id': assignment.pk})
        response = client.post(url, {'condition_returned': 'GOOD'})
        assert response.status_code == 302  # redirect on success (asset_list)
        asset.refresh_from_db()
        assert asset.status == 'AVAILABLE'
        assignment.refresh_from_db()
        assert assignment.date_returned is not None

    def test_technician_cannot_return_someone_elses_asset(self, client, admin_user, tech_user, other_tech_user, asset):
        """The actual IDOR fix: tech1 must not be able to return an
        asset assigned to tech2."""
        assignment = AssetAssignment.objects.create(
            asset=asset,
            assigned_to=other_tech_user,
            assigned_by=admin_user,
            purpose='Field shoot',
        )
        asset.status = 'ASSIGNED'
        asset.assigned_to = other_tech_user
        asset.save()

        client.login(username='tech1', password='pass12345')
        url = reverse('return_asset', kwargs={'assignment_id': assignment.pk})
        response = client.post(url, {'condition_returned': 'GOOD'})
        assert response.status_code == 302
        asset.refresh_from_db()
        assert asset.status == 'ASSIGNED'  # unchanged - return was blocked
        assignment.refresh_from_db()
        assert assignment.date_returned is None


@pytest.mark.django_db
class TestScanAddAssetRequiresAdmin:
    def test_technician_cannot_create_asset_via_scan(self, client, tech_user):
        client.login(username='tech1', password='pass12345')
        url = reverse('scan_add_asset')
        response = client.post(url, {'qr_data': 'CUSTODY|CST-FAKE-0001|SN123'})
        assert response.status_code == 302
        assert not Asset.objects.filter(asset_tag='CST-FAKE-0001').exists()


@pytest.mark.django_db
class TestGenerateReportRequiresAdmin:
    def test_technician_cannot_export_report(self, client, tech_user, asset):
        client.login(username='tech1', password='pass12345')
        url = reverse('generate_report')
        response = client.post(url, {'report_type': 'inventory'})
        assert response.status_code == 302
        assert response['Content-Type'] != 'text/csv' if 'Content-Type' in response else True


@pytest.mark.django_db
class TestAssignmentApiIdorFixed:
    """The API previously let any authenticated user create/return
    assignments for assets they had no business touching (IDOR)."""

    def test_technician_cannot_create_assignment_via_api(self, tech_user, other_tech_user, asset):
        api_client = APIClient()
        api_client.force_authenticate(user=tech_user)
        response = api_client.post('/api/assignments/', {
            'asset': asset.pk,
            'assigned_to': other_tech_user.pk,
            'purpose': 'Unauthorized issue attempt',
            'condition_out': 'GOOD',
        }, format='json')
        assert response.status_code == 403

    def test_technician_can_return_own_assignment_via_api(self, admin_user, tech_user, asset):
        assignment = AssetAssignment.objects.create(
            asset=asset,
            assigned_to=tech_user,
            assigned_by=admin_user,
            purpose='Field shoot',
        )
        api_client = APIClient()
        api_client.force_authenticate(user=tech_user)
        response = api_client.post(f'/api/assignments/{assignment.pk}/return_asset/')
        assert response.status_code == 200
        assignment.refresh_from_db()
        assert assignment.date_returned is not None

    def test_technician_cannot_return_someone_elses_assignment_via_api(self, admin_user, tech_user, other_tech_user, asset):
        assignment = AssetAssignment.objects.create(
            asset=asset,
            assigned_to=other_tech_user,
            assigned_by=admin_user,
            purpose='Field shoot',
        )
        api_client = APIClient()
        api_client.force_authenticate(user=tech_user)
        response = api_client.post(f'/api/assignments/{assignment.pk}/return_asset/')
        assert response.status_code == 403
        assignment.refresh_from_db()
        assert assignment.date_returned is None

    def test_admin_can_create_assignment_via_api(self, admin_user, tech_user, asset):
        api_client = APIClient()
        api_client.force_authenticate(user=admin_user)
        response = api_client.post('/api/assignments/', {
            'asset': asset.pk,
            'assigned_to': tech_user.pk,
            'purpose': 'Authorized issue',
            'condition_out': 'GOOD',
        }, format='json')
        assert response.status_code in (200, 201)

    def test_any_authenticated_user_can_read_assignments(self, tech_user, admin_user, asset):
        """Reads should stay open to any authenticated user — this
        confirms the fix didn't over-restrict GET requests."""
        AssetAssignment.objects.create(
            asset=asset, assigned_to=tech_user, assigned_by=admin_user, purpose='x',
        )
        api_client = APIClient()
        api_client.force_authenticate(user=tech_user)
        response = api_client.get('/api/assignments/')
        assert response.status_code == 200


@pytest.mark.django_db
class TestDashboardActivityFeedScoping:
    """The dashboard's 'Recent Activity' widget previously showed every
    user's audit log entries to any logged-in user, bypassing the role
    restriction that /audit-logs/ (AuditLogListView) correctly enforces.
    Found during live UAT - a technician could see admin's full activity
    feed (logins, scans, exports, deletions) straight from the dashboard.
    """

    def test_technician_dashboard_only_shows_own_activity(self, client, admin_user, tech_user):
        from asset_management.models import AuditLog
        AuditLog.objects.create(user=admin_user, action='LOGIN', description='admin action')
        AuditLog.objects.create(user=tech_user, action='LOGIN', description='tech action')

        client.login(username='tech1', password='pass12345')
        response = client.get(reverse('dashboard'))
        logs = list(response.context['recent_logs'])

        assert all(log.user_id == tech_user.id for log in logs)
        assert any(log.description == 'tech action' for log in logs)
        assert not any(log.description == 'admin action' for log in logs)

    def test_admin_dashboard_shows_org_wide_activity(self, client, admin_user, tech_user):
        from asset_management.models import AuditLog
        AuditLog.objects.create(user=admin_user, action='LOGIN', description='admin action')
        AuditLog.objects.create(user=tech_user, action='LOGIN', description='tech action')

        client.login(username='admin1', password='pass12345')
        response = client.get(reverse('dashboard'))
        logs = list(response.context['recent_logs'])
        descriptions = {log.description for log in logs}

        assert 'admin action' in descriptions
        assert 'tech action' in descriptions
    """A user created outside the normal signup signal (e.g. via a
    script or fixture without triggering post_save) should be treated
    as non-admin, not crash the permission check."""

    def test_admin_check_is_safe_without_profile(self, db):
        from asset_management.permissions import user_is_admin
        user = User.objects.create_user(username='no_profile_user', password='x')
        user.profile.delete()
        user.refresh_from_db()
        # Should not raise RelatedObjectDoesNotExist
        assert user_is_admin(user) is False
