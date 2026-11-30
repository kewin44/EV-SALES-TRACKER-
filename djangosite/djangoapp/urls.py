from django.urls import path
from . import views

urlpatterns = [
    # Hub / Landing Page
    path('', views.hub, name='hub'),

    # Practical 4: Fetch API with Django Backend
    path('students/', views.student_page, name='student_page'),
    path('api/students/', views.student_data, name='student_data'),
    path('api/students/create/', views.student_create_api, name='student_create_api'),

    # Practical 1: File Uploads in Django
    path('upload/', views.document_upload_view, name='document_upload'),
    path('upload/<int:pk>/delete/', views.document_delete_view, name='document_delete'),
]

