import os
from django.db import models


class Student(models.Model):
    """Student model for Practical 4 (Fetch API with Django Backend)."""
    name = models.CharField(max_length=100)
    course = models.CharField(max_length=100)
    age = models.PositiveIntegerField()
    email = models.EmailField(max_length=150, blank=True, null=True)

    def __str__(self):
        return self.name


class Document(models.Model):
    """Document model for Practical 1 (File Uploads in Django)."""
    title = models.CharField(max_length=150)
    file = models.FileField(upload_to='documents/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    file_size = models.PositiveIntegerField(default=0, help_text="Size in bytes")

    def __str__(self):
        return self.title

    def extension(self):
        name, ext = os.path.splitext(self.file.name)
        return ext.lower()

    def size_in_kb(self):
        return round(self.file_size / 1024, 2)

