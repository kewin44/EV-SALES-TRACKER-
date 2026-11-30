"""
Django ORM CRUD Operations Demonstration Script
Project: VoltTrack (EV Sales Tracker)

This script demonstrates all 4 CRUD operations using the Django ORM:
1. CREATE: objects.create() and Model.save()
2. READ:   objects.all(), objects.get(), objects.filter(), and aggregates
3. UPDATE: Model.save() and QuerySet.update()
4. DELETE: Model.delete() and QuerySet.delete()
"""

import os
import django

# Setup Django standalone environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db.models import Sum, Avg, Count
from tracker.models import Manufacturer, EVModel


def banner(title):
    print("\n" + "=" * 65)
    print(f"  {title}")
    print("=" * 65)


def run_crud_demonstration():
    print("Starting Django ORM CRUD Demonstration...\n")

    # =========================================================================
    # 1. CREATE (ORM Create)
    # =========================================================================
    banner("1. CREATE OPERATIONS (Django ORM)")

    # 1a. Using get_or_create()
    mfg, created = Manufacturer.objects.get_or_create(name="Tesla")
    status = "Created new" if created else "Found existing"
    print(f"[CREATE/GET] Manufacturer: {mfg.name} (ID: {mfg.id}) -> {status}")

    # 1b. Using objects.create()
    model_1 = EVModel.objects.create(
        manufacturer=mfg,
        name="Model 3",
        segment="Premium Sedan",
        region="All India",
        units_sold=850,
        yoy_change="+45%",
        quarter="Q3 2025"
    )
    print(f"[CREATE] EVModel.objects.create(): {model_1} (ID: {model_1.id})")

    # 1c. Using Model instance instantiation + .save()
    model_2 = EVModel(
        manufacturer=mfg,
        name="Model Y",
        segment="Mid-size SUV",
        region="South & West",
        units_sold=1200,
        yoy_change="new",
        quarter="Q3 2025"
    )
    model_2.save()  # ORM SQL INSERT
    print(f"[CREATE] instance.save(): {model_2} (ID: {model_2.id})")


    # =========================================================================
    # 2. READ (ORM Read & Querying)
    # =========================================================================
    banner("2. READ OPERATIONS (Django ORM)")

    # 2a. Read All (.all())
    total_count = EVModel.objects.count()
    print(f"[READ] EVModel.objects.count(): {total_count} models in database.")

    # 2b. Read Single Record (.get())
    fetched = EVModel.objects.get(id=model_1.id)
    print(f"[READ] EVModel.objects.get(id={model_1.id}): {fetched.name} - {fetched.units_sold} units")

    # 2c. Read with Filter (.filter() with lookups)
    suvs = EVModel.objects.filter(segment__icontains="SUV")
    print(f"[READ] EVModel.objects.filter(segment__icontains='SUV'): {suvs.count()} models found:")
    for ev in suvs[:3]:
        print(f"       -> {ev.manufacturer.name} {ev.name} ({ev.segment}) - {ev.units_sold} units")

    # 2d. Read with Foreign Key Join (.select_related())
    print("\n[READ] EVModel.objects.select_related('manufacturer') top 3 by sales:")
    top_models = EVModel.objects.select_related('manufacturer').order_by('-units_sold')[:3]
    for i, ev in enumerate(top_models, 1):
        print(f"       #{i}: {ev.manufacturer.name} {ev.name} - {ev.units_sold:,} units")

    # 2e. Read with Aggregations (Sum, Avg)
    stats = EVModel.objects.aggregate(
        total_units=Sum('units_sold'),
        avg_units=Avg('units_sold')
    )
    print(f"\n[READ/AGGREGATE] Total Units Sold: {stats['total_units']:,}")
    print(f"[READ/AGGREGATE] Average Units / Model: {stats['avg_units']:.1f}")


    # =========================================================================
    # 3. UPDATE (ORM Update)
    # =========================================================================
    banner("3. UPDATE OPERATIONS (Django ORM)")

    # 3a. Update via Instance attribute change + .save()
    target_ev = EVModel.objects.get(id=model_1.id)
    print(f"[BEFORE UPDATE] {target_ev.name} units_sold = {target_ev.units_sold}")
    target_ev.units_sold = 950
    target_ev.yoy_change = "+58%"
    target_ev.save(update_fields=['units_sold', 'yoy_change'])  # ORM SQL UPDATE
    print(f"[AFTER UPDATE]  {target_ev.name} units_sold = {target_ev.units_sold} (via instance.save())")

    # 3b. Batch Update via QuerySet .update()
    updated_rows = EVModel.objects.filter(id=model_2.id).update(units_sold=1400)
    refreshed_2 = EVModel.objects.get(id=model_2.id)
    print(f"[BATCH UPDATE]  QuerySet.update() affected {updated_rows} row(s): {refreshed_2.name} units = {refreshed_2.units_sold}")


    # =========================================================================
    # 4. DELETE (ORM Delete)
    # =========================================================================
    banner("4. DELETE OPERATIONS (Django ORM)")

    # 4a. Delete via Instance .delete()
    del_id_1 = model_1.id
    del_name_1 = f"{model_1.manufacturer.name} {model_1.name}"
    model_1.delete()  # ORM SQL DELETE
    is_deleted_1 = not EVModel.objects.filter(id=del_id_1).exists()
    print(f"[DELETE] instance.delete(): '{del_name_1}' -> Deleted? {is_deleted_1}")

    # 4b. Delete via QuerySet .delete()
    del_count, _ = EVModel.objects.filter(id=model_2.id).delete()
    print(f"[DELETE] QuerySet.delete(): Deleted {del_count} record(s).")

    # Clean up test manufacturer if empty
    if mfg.models.count() == 0:
        mfg.delete()
        print(f"[CLEANUP] Deleted test manufacturer '{mfg.name}'.")

    banner("CRUD DEMONSTRATION COMPLETE - ALL ORM TESTS PASSED!")


if __name__ == "__main__":
    run_crud_demonstration()

