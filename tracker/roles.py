from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth.models import Group


# =====================================================================
# Role Hierarchy: admin > editor > viewer
# =====================================================================
ROLE_HIERARCHY = {
    'admin': 3,
    'editor': 2,
    'viewer': 1,
}


def get_user_role(user):
    """Return the highest role for a user, or 'viewer' by default."""
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return 'admin'
    groups = user.groups.values_list('name', flat=True)
    best_role = 'viewer'
    best_level = 0
    for g in groups:
        level = ROLE_HIERARCHY.get(g, 0)
        if level > best_level:
            best_level = level
            best_role = g
    return best_role


def has_role(user, minimum_role):
    """Check if user meets the minimum role requirement."""
    user_role = get_user_role(user)
    if user_role is None:
        return False
    return ROLE_HIERARCHY.get(user_role, 0) >= ROLE_HIERARCHY.get(minimum_role, 0)


def assign_role(user, role_name):
    """Assign a role (Django Group) to a user."""
    group, _ = Group.objects.get_or_create(name=role_name)
    user.groups.add(group)


# =====================================================================
# Decorators for Role-Based Access Control
# =====================================================================

def login_required_with_message(view_func):
    """Redirect to login with a message if not authenticated."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Please log in to access this page.')
            return redirect('tracker:login')
        return view_func(request, *args, **kwargs)
    return wrapper


def role_required(minimum_role):
    """
    Decorator that enforces a minimum role level.
    Usage: @role_required('editor') or @role_required('admin')
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.warning(request, 'Please log in to access this page.')
                return redirect('tracker:login')
            if not has_role(request.user, minimum_role):
                user_role = get_user_role(request.user)
                messages.error(
                    request,
                    f'Access denied. Your role is "{user_role}" but '
                    f'"{minimum_role}" or higher is required for this action.'
                )
                return redirect('tracker:sales_data')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator

