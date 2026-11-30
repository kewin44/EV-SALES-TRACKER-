from .roles import get_user_role, has_role
from .models import UserProfile


def auth_roles(request):
    """
    Context processor providing:
    1. User role, permission flags (RBAC), and UserProfile
    2. Session information (visit count, recently viewed models)
    3. Cookie information (last visit timestamp, theme preference)
    """
    context = {}

    # 1. RBAC & Profile Information
    if request.user.is_authenticated:
        role = get_user_role(request.user)
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        context.update({
            'user_role': role,
            'can_edit': has_role(request.user, 'editor'),
            'can_delete': has_role(request.user, 'admin'),
            'user_profile': profile,
        })
    else:
        context.update({
            'user_role': None,
            'can_edit': False,
            'can_delete': False,
            'user_profile': None,
        })

    # 2. Session-based Information
    context['session_visit_count'] = request.session.get('visit_count', 1)
    context['recently_viewed_models'] = request.session.get('recently_viewed', [])
    context['session_key'] = request.session.session_key

    # 3. Cookie-based Information
    context['cookie_last_visit'] = request.COOKIES.get('last_visit_time')
    context['cookie_theme'] = request.COOKIES.get('site_theme', 'default')

    return context
