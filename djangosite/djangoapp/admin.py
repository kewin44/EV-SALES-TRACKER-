from django.contrib import admin
from .models import Student, Document


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'course', 'age', 'email')
    search_fields = ('name', 'course', 'email')
    list_filter = ('course',)


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'file', 'file_size', 'uploaded_at')
    search_fields = ('title',)

