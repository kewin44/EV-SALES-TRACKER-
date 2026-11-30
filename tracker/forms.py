import os
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import (
    EVModel, Manufacturer, EVDocument,
    VehicleSegment, SalesRegion, QuarterlySalesRecord, VehicleReview, UserProfile
)

ALLOWED_DOCUMENT_EXTENSIONS = [
    '.pdf', '.csv', '.xlsx', '.xls', '.docx', '.txt', '.png', '.jpg', '.jpeg', '.json'
]
MAX_DOCUMENT_SIZE_MB = 10  # 10 Megabytes

ALLOWED_AVATAR_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.webp', '.gif']
MAX_AVATAR_SIZE_MB = 5  # 5 Megabytes


# =====================================================================
# Authentication Forms
# =====================================================================

class SignupForm(UserCreationForm):
    """User registration form with email and role selection."""
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'you@example.com'})
    )
    ROLE_CHOICES = [
        ('viewer', 'Viewer — can only view sales data'),
        ('editor', 'Editor — can create and edit records'),
        ('admin', 'Admin — full access including delete'),
    ]
    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-input'}),
        help_text='Your role determines what actions you can perform.',
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2', 'role']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-input', 'placeholder': 'Choose a username'})
        self.fields['password1'].widget.attrs.update({'class': 'form-input', 'placeholder': 'Create a password'})
        self.fields['password2'].widget.attrs.update({'class': 'form-input', 'placeholder': 'Confirm password'})


class LoginForm(forms.Form):
    """Simple login form."""
    username = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Username', 'autofocus': True})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-input', 'placeholder': 'Password'})
    )


# =====================================================================
# EV Model Forms
# =====================================================================

class EVModelForm(forms.ModelForm):
    """Form to Create and Update EV Model records."""
    class Meta:
        model = EVModel
        fields = ['manufacturer', 'name', 'segment', 'region', 'units_sold', 'yoy_change', 'quarter']
        widgets = {
            'manufacturer': forms.Select(attrs={'class': 'form-input'}),
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Nexon EV'}),
            'segment': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Compact SUV'}),
            'region': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. North & West'}),
            'units_sold': forms.NumberInput(attrs={'class': 'form-input', 'min': '0'}),
            'yoy_change': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. +38% or new'}),
            'quarter': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Q3 2025'}),
        }


class ManufacturerForm(forms.ModelForm):
    """Form to Create and Update Manufacturer records."""
    class Meta:
        model = Manufacturer
        fields = ['name']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Manufacturer name'}),
        }


# =====================================================================
# Document Upload Form (File Uploading & Downloading)
# =====================================================================

class EVDocumentUploadForm(forms.ModelForm):
    """
    Form for uploading EV reports, datasets, datasheets, and brochures.
    Validates file extension and maximum file size (10 MB).
    """
    class Meta:
        model = EVDocument
        fields = ['title', 'category', 'description', 'file']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'e.g. Q3 2025 Indian EV Market Sales Report'
            }),
            'category': forms.Select(attrs={'class': 'form-input'}),
            'description': forms.Textarea(attrs={
                'class': 'form-input',
                'placeholder': 'Provide a brief summary or notes about this document...',
                'rows': 3
            }),
            'file': forms.FileInput(attrs={'class': 'form-file-input'}),
        }

    def clean_file(self):
        uploaded_file = self.cleaned_data.get('file')
        if not uploaded_file:
            raise forms.ValidationError("Please select a file to upload.")

        # 1. Extension validation
        ext = os.path.splitext(uploaded_file.name)[1].lower()
        if ext not in ALLOWED_DOCUMENT_EXTENSIONS:
            raise forms.ValidationError(
                f"Unsupported format '{ext}'. Allowed extensions: {', '.join(ALLOWED_DOCUMENT_EXTENSIONS)}"
            )

        # 2. File size validation
        max_bytes = MAX_DOCUMENT_SIZE_MB * 1024 * 1024
        if uploaded_file.size > max_bytes:
            raise forms.ValidationError(
                f"File size exceeds limit ({round(uploaded_file.size / (1024 * 1024), 2)} MB). Maximum allowed is {MAX_DOCUMENT_SIZE_MB} MB."
            )

        return uploaded_file


# =====================================================================
# Regional Quarterly Sales & Review Forms
# =====================================================================

class QuarterlySalesRecordForm(forms.ModelForm):
    """ModelForm for adding/updating regional quarterly sales (M2M junction table)."""
    class Meta:
        model = QuarterlySalesRecord
        fields = ['ev_model', 'sales_region', 'quarter', 'units_sold', 'revenue_crores']
        widgets = {
            'ev_model': forms.Select(attrs={'class': 'form-input'}),
            'sales_region': forms.Select(attrs={'class': 'form-input'}),
            'quarter': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Q3 2025'}),
            'units_sold': forms.NumberInput(attrs={'class': 'form-input', 'min': '0'}),
            'revenue_crores': forms.NumberInput(attrs={'class': 'form-input', 'min': '0', 'step': '0.01'}),
        }


class VehicleReviewForm(forms.ModelForm):
    """ModelForm for submitting a rating (1-5) and review on an EV model."""
    class Meta:
        model = VehicleReview
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.Select(
                choices=[(i, f'{i} / 5') for i in range(5, 0, -1)],
                attrs={'class': 'form-input'}
            ),
            'comment': forms.Textarea(attrs={
                'class': 'form-input',
                'rows': 3,
                'placeholder': 'Share your review of range, charging, or value...'
            }),
        }


class SalesRegionForm(forms.ModelForm):
    """ModelForm for managing sales regions."""
    class Meta:
        model = SalesRegion
        fields = ['name', 'hub_city', 'charging_stations']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Central'}),
            'hub_city': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Bhopal'}),
            'charging_stations': forms.NumberInput(attrs={'class': 'form-input', 'min': '0'}),
        }


# =====================================================================
# User Profile & Avatar Forms
# =====================================================================

class ProfileImageForm(forms.ModelForm):
    """Form for uploading and validating a user's profile avatar image."""
    class Meta:
        model = UserProfile
        fields = ['avatar']
        widgets = {
            'avatar': forms.FileInput(attrs={
                'class': 'avatar-file-input',
                'accept': 'image/jpeg,image/png,image/webp,image/gif',
            }),
        }

    def clean_avatar(self):
        uploaded_file = self.cleaned_data.get('avatar')
        if not uploaded_file:
            raise forms.ValidationError("Please choose an image file to upload.")

        ext = os.path.splitext(uploaded_file.name)[1].lower()
        if ext not in ALLOWED_AVATAR_EXTENSIONS:
            raise forms.ValidationError(
                f"Unsupported image format '{ext}'. Allowed formats: {', '.join(ALLOWED_AVATAR_EXTENSIONS)}"
            )

        max_bytes = MAX_AVATAR_SIZE_MB * 1024 * 1024
        if uploaded_file.size > max_bytes:
            size_mb = round(uploaded_file.size / (1024 * 1024), 2)
            raise forms.ValidationError(
                f"Image is too large ({size_mb} MB). Maximum allowed size is {MAX_AVATAR_SIZE_MB} MB."
            )

        # Verify the file is a valid image using Pillow
        try:
            from PIL import Image
            img = Image.open(uploaded_file)
            img.verify()
            uploaded_file.seek(0)
        except Exception:
            raise forms.ValidationError(
                "The uploaded file could not be verified as a valid image."
            )

        return uploaded_file


class ProfileInfoForm(forms.Form):
    """Form for updating user display details and profile bio."""
    first_name = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'First name'})
    )
    last_name = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Last name'})
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'you@example.com'})
    )
    bio = forms.CharField(
        max_length=250,
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-input',
            'rows': 3,
            'placeholder': 'Tell teammates a little about your role or focus...'
        })
    )

