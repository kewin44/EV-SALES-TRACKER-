from django.urls import path
from . import views

app_name = 'tracker'

urlpatterns = [
    # Authentication: Signup, Login, Logout
    path('signup/', views.user_signup, name='signup'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    # User Profile & Avatar Management
    path('profile/', views.profile_view, name='profile'),
    path('profile/remove-avatar/', views.profile_remove_avatar, name='profile_remove_avatar'),

    # READ: Home, Analytics Dashboard & Sales Data List (requires login, any role)
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('sales-data/', views.sales_data, name='sales_data'),

    # CREATE: Add new EV Model (requires editor role)
    path('sales-data/add/', views.model_create, name='model_create'),

    # READ: Detail view for an EV Model (requires login, any role)
    path('sales-data/<int:pk>/', views.model_detail, name='model_detail'),

    # UPDATE: Edit an existing EV Model (requires editor role)
    path('sales-data/<int:pk>/edit/', views.model_update, name='model_update'),

    # DELETE: Delete an existing EV Model (requires admin role)
    path('sales-data/<int:pk>/delete/', views.model_delete, name='model_delete'),

    # FILE UPLOADING & DOWNLOADING (Reports, Datasets, Spec Sheets)
    path('documents/', views.document_list, name='document_list'),
    path('documents/upload/', views.document_upload, name='document_upload'),
    path('documents/<int:pk>/download/', views.document_download, name='document_download'),
    path('documents/<int:pk>/delete/', views.document_delete, name='document_delete'),

    # About & Contact (public)
    path('about/', views.about, name='about'),

    # SESSION & COOKIE MANAGEMENT
    path('session-info/', views.session_info, name='session_info'),
    path('session-info/clear/', views.session_clear, name='session_clear'),
    path('session-info/cookie/set/', views.set_custom_cookie, name='set_custom_cookie'),
    path('session-info/cookie/delete/', views.delete_custom_cookie, name='delete_custom_cookie'),

    # GIT VERSION CONTROL
    path('version-control/', views.version_control, name='version_control'),
    path('version-control/commit/', views.version_control_commit, name='version_control_commit'),

    # AJAX / FETCH API ENDPOINTS
    path('api/sales-search/', views.api_sales_search, name='api_sales_search'),
    path('api/sales-data/<int:pk>/reviews/', views.api_add_review, name='api_add_review'),
    path('regional-sales/add/', views.regional_sales_create, name='regional_sales_create'),
]
