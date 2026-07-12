"""
Custody Permissions
==================
Single source of truth for role checks. Every view that needs an
admin/supervisor gate should use these instead of inlining
`request.user.profile.is_admin()` checks, so there is exactly one
place to audit and one place to fix if the role model changes.
"""
from functools import wraps

from django.contrib.auth.mixins import UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.contrib import messages


def user_is_admin(user):
    """True if the user is a superuser or has the ADMIN profile role.

    Safe against users with no profile (e.g. created outside the
    normal signup signal, such as via fixtures or `createsuperuser`
    in a script) — those users are simply treated as non-admin
    rather than raising RelatedObjectDoesNotExist.
    """
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    profile = getattr(user, 'profile', None)
    return bool(profile and profile.is_admin())


def user_is_admin_or_supervisor(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    profile = getattr(user, 'profile', None)
    return bool(profile and (profile.is_admin() or profile.role == 'SUPERVISOR'))


class AdminRequiredMixin(UserPassesTestMixin):
    """Class-based-view mixin: require admin/superuser role.

    Use alongside LoginRequiredMixin (put LoginRequiredMixin first so
    unauthenticated users get redirected to login rather than a 403).
    """
    permission_denied_message = "Admin access required for this action."

    def test_func(self):
        return user_is_admin(self.request.user)


class AdminOrSupervisorRequiredMixin(UserPassesTestMixin):
    permission_denied_message = "Admin or supervisor access required for this action."

    def test_func(self):
        return user_is_admin_or_supervisor(self.request.user)


def admin_required(view_func):
    """Function-view decorator equivalent of AdminRequiredMixin.

    Redirects (rather than 403s) with a flash message, matching the
    existing UX pattern used elsewhere in this app (e.g. network_scan_view).
    """
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not user_is_admin(request.user):
            messages.error(request, 'Permission denied. Admin access required.')
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return _wrapped
