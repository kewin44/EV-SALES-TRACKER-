from django.contrib import admin
from .models import (
    Manufacturer, VehicleSegment, SalesRegion,
    EVModel, QuarterlySalesRecord, VehicleReview, EVDocument, UserProfile
)


@admin.register(Manufacturer)
class ManufacturerAdmin(admin.ModelAdmin):
    list_display = ('name', 'country', 'founded_year')
    search_fields = ('name', 'country')


@admin.register(VehicleSegment)
class VehicleSegmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'avg_range_km')
    search_fields = ('name',)


@admin.register(SalesRegion)
class SalesRegionAdmin(admin.ModelAdmin):
    list_display = ('name', 'hub_city', 'charging_stations')
    search_fields = ('name', 'hub_city')


@admin.register(EVModel)
class EVModelAdmin(admin.ModelAdmin):
    list_display = ('manufacturer', 'name', 'segment', 'region', 'units_sold', 'battery_kwh', 'base_price_lakhs', 'yoy_change', 'quarter')
    list_filter = ('segment', 'quarter', 'manufacturer')
    search_fields = ('name', 'manufacturer__name')


@admin.register(QuarterlySalesRecord)
class QuarterlySalesRecordAdmin(admin.ModelAdmin):
    list_display = ('ev_model', 'sales_region', 'quarter', 'units_sold', 'revenue_crores')
    list_filter = ('quarter', 'sales_region')
    search_fields = ('ev_model__name', 'sales_region__name')


@admin.register(VehicleReview)
class VehicleReviewAdmin(admin.ModelAdmin):
    list_display = ('ev_model', 'author', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('ev_model__name', 'author__username', 'comment')


@admin.register(EVDocument)
class EVDocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'related_model', 'file', 'file_size', 'download_count', 'uploaded_by', 'uploaded_at')
    list_filter = ('category', 'uploaded_at')
    search_fields = ('title', 'description', 'uploaded_by__username')


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'has_avatar', 'bio', 'updated_at')
    search_fields = ('user__username', 'user__email', 'bio')
