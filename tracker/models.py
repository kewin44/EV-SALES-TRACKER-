import os
from django.db import models
from django.db.models import Q
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User


class Manufacturer(models.Model):
    """An electric vehicle manufacturer tracked by VoltTrack."""
    name = models.CharField(max_length=100, unique=True)
    country = models.CharField(max_length=60, default='India')
    founded_year = models.PositiveIntegerField(default=1945)

    class Meta:
        ordering = ['name']
        constraints = [
            models.CheckConstraint(
                condition=Q(founded_year__gte=1880),
                name='chk_manufacturer_founded_year'
            ),
        ]

    def __str__(self):
        return self.name


class VehicleSegment(models.Model):
    """Normalized vehicle segment lookup table (3NF)."""
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True, default='')
    avg_range_km = models.PositiveIntegerField(default=350)

    class Meta:
        ordering = ['name']
        constraints = [
            models.CheckConstraint(
                condition=Q(avg_range_km__gt=0),
                name='chk_segment_avg_range_gt_zero'
            ),
        ]

    def __str__(self):
        return self.name


class SalesRegion(models.Model):
    """Geographic sales region in India."""
    name = models.CharField(max_length=50, unique=True)
    hub_city = models.CharField(max_length=80)
    charging_stations = models.PositiveIntegerField(default=100)

    class Meta:
        ordering = ['name']
        constraints = [
            models.CheckConstraint(
                condition=Q(charging_stations__gte=0),
                name='chk_region_charging_stations_nonneg'
            ),
        ]

    def __str__(self):
        return self.name


class EVModel(models.Model):
    """A specific electric vehicle model with its specifications and sales summary."""
    manufacturer = models.ForeignKey(
        Manufacturer, on_delete=models.CASCADE, related_name='models'
    )
    segment_category = models.ForeignKey(
        VehicleSegment, on_delete=models.SET_NULL, null=True, blank=True, related_name='ev_models'
    )
    name = models.CharField(max_length=100)
    segment = models.CharField(max_length=50)
    region = models.CharField(max_length=100)
    units_sold = models.PositiveIntegerField(default=0)
    battery_kwh = models.DecimalField(max_digits=5, decimal_places=1, default=40.0)
    base_price_lakhs = models.DecimalField(max_digits=6, decimal_places=2, default=14.99)
    yoy_change = models.CharField(max_length=20, help_text="Year-over-year change, e.g. '+38%' or 'new'")
    quarter = models.CharField(max_length=10, default='Q3 2025')
    regions = models.ManyToManyField(
        SalesRegion, through='QuarterlySalesRecord', related_name='ev_models'
    )

    class Meta:
        ordering = ['-units_sold']
        constraints = [
            models.UniqueConstraint(
                fields=['manufacturer', 'name'],
                name='unique_manufacturer_model_name'
            ),
            models.CheckConstraint(
                condition=Q(units_sold__gte=0),
                name='chk_evmodel_units_nonneg'
            ),
            models.CheckConstraint(
                condition=Q(battery_kwh__gt=0),
                name='chk_evmodel_battery_positive'
            ),
            models.CheckConstraint(
                condition=Q(base_price_lakhs__gt=0),
                name='chk_evmodel_price_positive'
            ),
        ]

    def __str__(self):
        return f"{self.manufacturer.name} {self.name}"


class QuarterlySalesRecord(models.Model):
    """
    Junction table implementing the Many-to-Many relationship between
    EVModel and SalesRegion with quarterly sales metrics.
    """
    ev_model = models.ForeignKey(
        EVModel, on_delete=models.CASCADE, related_name='quarterly_records'
    )
    sales_region = models.ForeignKey(
        SalesRegion, on_delete=models.CASCADE, related_name='quarterly_records'
    )
    quarter = models.CharField(max_length=10, default='Q3 2025')
    units_sold = models.PositiveIntegerField(default=0)
    revenue_crores = models.DecimalField(max_digits=8, decimal_places=2, default=0.00)

    class Meta:
        ordering = ['-quarter', '-units_sold']
        constraints = [
            models.UniqueConstraint(
                fields=['ev_model', 'sales_region', 'quarter'],
                name='unique_model_region_quarter'
            ),
            models.CheckConstraint(
                condition=Q(units_sold__gte=0),
                name='chk_qsr_units_nonneg'
            ),
            models.CheckConstraint(
                condition=Q(revenue_crores__gte=0),
                name='chk_qsr_revenue_nonneg'
            ),
        ]

    def __str__(self):
        return f"{self.ev_model} - {self.sales_region.name} ({self.quarter}): {self.units_sold}"


class VehicleReview(models.Model):
    """User review and rating (1-5) for an EVModel."""
    ev_model = models.ForeignKey(
        EVModel, on_delete=models.CASCADE, related_name='reviews'
    )
    author = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='ev_reviews'
    )
    rating = models.PositiveSmallIntegerField(default=5)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=Q(rating__gte=1) & Q(rating__lte=5),
                name='chk_review_rating_1_to_5'
            ),
        ]

    def __str__(self):
        return f"{self.ev_model} ({self.rating}/5 by {self.author.username})"


class EVDocument(models.Model):
    """
    Uploaded reports, raw datasets, technical datasheets, and brochures.
    Supports file uploading, validation, and direct downloading.
    """
    CATEGORY_CHOICES = [
        ('report', 'Quarterly Sales Report (PDF)'),
        ('dataset', 'Raw Sales Dataset (CSV/Excel)'),
        ('specsheet', 'Technical Spec Sheet (PDF/DOCX)'),
        ('brochure', 'EV Brochure / Presentation'),
        ('other', 'General Document'),
    ]

    title = models.CharField(max_length=200)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default='report')
    description = models.TextField(blank=True, help_text="Brief description of the document.")
    file = models.FileField(upload_to='ev_documents/%Y/%m/')
    related_model = models.ForeignKey(
        EVModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='documents'
    )
    uploaded_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='uploaded_documents'
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    file_size = models.PositiveIntegerField(default=0, help_text="File size in bytes")
    download_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-uploaded_at']
        constraints = [
            models.CheckConstraint(
                condition=Q(file_size__gte=0),
                name='chk_evdoc_filesize_nonneg'
            ),
            models.CheckConstraint(
                condition=Q(download_count__gte=0),
                name='chk_evdoc_download_nonneg'
            ),
        ]

    def __str__(self):
        return self.title

    def extension(self):
        name, ext = os.path.splitext(self.file.name)
        return ext.lower().replace('.', '')

    def filename_only(self):
        return os.path.basename(self.file.name)

    def size_formatted(self):
        """Format file size in KB or MB."""
        if self.file_size < 1024 * 1024:
            return f"{round(self.file_size / 1024, 1)} KB"
        return f"{round(self.file_size / (1024 * 1024), 2)} MB"


class UserProfile(models.Model):
    """Extended profile for storing a user's avatar image and bio."""
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='profile'
    )
    avatar = models.ImageField(
        upload_to='profile_images/%Y/%m/',
        blank=True,
        null=True,
        help_text='Profile photo (JPG, PNG, WEBP, GIF — max 5 MB).'
    )
    bio = models.CharField(
        max_length=250,
        blank=True,
        default='',
        help_text='Short bio or role description.'
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['user__username']

    def __str__(self):
        return f"Profile({self.user.username})"

    @property
    def has_avatar(self):
        return bool(self.avatar and self.avatar.name)

    def get_initials(self):
        """Return 1-2 uppercase initials for avatar fallback."""
        first = (self.user.first_name or '').strip()
        last = (self.user.last_name or '').strip()
        if first and last:
            return f"{first[0]}{last[0]}".upper()
        username = (self.user.username or 'U').strip()
        return username[:2].upper()

    def delete_avatar_file(self):
        """Safely remove the current avatar file from disk if it exists."""
        if self.avatar and self.avatar.name:
            try:
                path = self.avatar.path
                if os.path.isfile(path):
                    os.remove(path)
            except (ValueError, OSError):
                pass


@receiver(post_save, sender=User)
def ensure_user_profile(sender, instance, created, **kwargs):
    """Automatically create a UserProfile whenever a new User is created."""
    if created:
        UserProfile.objects.get_or_create(user=instance)
