import os
from django import forms
from .models import Document, Student

ALLOWED_EXTENSIONS = ['.pdf', '.docx', '.txt', '.png', '.jpg', '.jpeg', '.csv']
MAX_FILE_SIZE_MB = 5  # 5 Megabytes


class DocumentUploadForm(forms.ModelForm):
    """Form for Practical 1: File uploads with extension and size validation."""
    class Meta:
        model = Document
        fields = ['title', 'file']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Enter a descriptive document title'
            }),
            'file': forms.FileInput(attrs={
                'class': 'form-file-input'
            }),
        }

    def clean_file(self):
        uploaded_file = self.cleaned_data.get('file')
        if not uploaded_file:
            raise forms.ValidationError("No file selected.")

        # 1. Validate file extension
        ext = os.path.splitext(uploaded_file.name)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise forms.ValidationError(
                f"Unsupported file format '{ext}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
            )

        # 2. Validate file size (max 5 MB)
        max_bytes = MAX_FILE_SIZE_MB * 1024 * 1024
        if uploaded_file.size > max_bytes:
            raise forms.ValidationError(
                f"File too large ({round(uploaded_file.size / (1024*1024), 2)} MB). Max limit is {MAX_FILE_SIZE_MB} MB."
            )

        return uploaded_file


class StudentForm(forms.ModelForm):
    """Form for adding student records."""
    class Meta:
        model = Student
        fields = ['name', 'course', 'age', 'email']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Aarav'}),
            'course': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. MSc Data Science'}),
            'age': forms.NumberInput(attrs={'class': 'form-input', 'placeholder': 'e.g. 22', 'min': 15, 'max': 99}),
            'email': forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'e.g. aarav@example.com'}),
        }

