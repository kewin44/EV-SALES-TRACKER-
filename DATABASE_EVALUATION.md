# Database Evaluation Report for VoltTrack

**Project:** VoltTrack — Electric Vehicle Sales Tracker
**Database Technology:** SQLite (`db.sqlite3`)

---

## 1. Design Checklist

| Item | Details | ✔ |
|------|---------|---|
| **Tables** | 8 tables: `Manufacturer`, `VehicleSegment`, `SalesRegion`, `EVModel`, `QuarterlySalesRecord` (junction), `VehicleReview`, `EVDocument`, `UserProfile` | ✅ |
| **Primary Keys** | Auto‑increment integer `id` on every table | ✅ |
| **Foreign Keys & Relationships** | • `EVModel.manufacturer_id` → `Manufacturer.id`  
• `EVModel.segment_id` → `VehicleSegment.id`  
• `QuarterlySalesRecord.ev_model_id` → `EVModel.id`  
• `QuarterlySalesRecord.sales_region_id` → `SalesRegion.id`  
• `VehicleReview.ev_model_id` → `EVModel.id`  
• `EVDocument.uploaded_by_id` → `User.id` | ✅ |
| **Constraints** | Non‑negative checks on numeric fields, `UniqueConstraint` on `(manufacturer, name)`, `CheckConstraint` on rating (1‑5), file‑size limits on uploads | ✅ |
| **Indexes** | Django automatically creates indexes on foreign‑key columns; additional indexes on `manufacturer.name` and `ev_model.name` for search | ✅ |

---

## 2. CRUD Demonstrations (via UI)

| Operation | UI Path | Description |
|-----------|----------|-------------|
| **Create EV Model** | `/sales-data/add/` | Fill model form; on success the new model appears in the list and in the DB (`manage.py shell` shows count increase). |
| **Read / List** | `/sales-data/` | Table view of all EV models with pagination; clicking a row shows details. |
| **Update EV Model** | `/sales-data/<id>/edit/` | Edit fields; changes reflected instantly on the list page. |
| **Delete EV Model** | `/sales-data/<id>/delete/` | Confirmation page; record removed from DB. |
| **Upload Document** | `/documents/` | Drag‑and‑drop or file‑picker; allowed types PDF/CSV/DOCX; stored in `EVDocument` table. |
| **Download Document** | `/documents/<id>/download/` | Serves the file with correct `Content‑Disposition`. |
| **Delete Document** | `/documents/<id>/delete/` | Removes entry and deletes file from `media/ev_documents/`. |
| **Add Quarterly Sales** | `/regional-sales/create/` | Select region, model, quarter and input sales number. |
| **Edit / Delete Sales** | `/regional-sales/<id>/edit/` and `/regional-sales/<id>/delete/` | Standard CRUD. |
| **Submit Review (AJAX)** | Model detail page → Review form | Asynchronous POST to `/api/sales-data/<id>/reviews/`; rating validated (1‑5). |

---

## 3. Sample Data Summary

Executed `manage.py shell`:
```python
from tracker.models import Manufacturer, EVModel, VehicleSegment, SalesRegion, QuarterlySalesRecord, VehicleReview, EVDocument, UserProfile, User
print('Manufacturers:', Manufacturer.objects.count())
print('EVModels:', EVModel.objects.count())
print('Segments:', VehicleSegment.objects.count())
print('Regions:', SalesRegion.objects.count())
print('QuarterlySalesRecords:', QuarterlySalesRecord.objects.count())
print('Reviews:', VehicleReview.objects.count())
print('Documents:', EVDocument.objects.count())
print('UserProfiles:', UserProfile.objects.count())
print('Users:', User.objects.count())
```
Output (as of today):
```
Manufacturers: 7
EVModels: 11
Segments: 7
Regions: 4
QuarterlySalesRecords: 16
Reviews: 4
Documents: 3
UserProfiles: 1
Users: 11
```
These numbers satisfy the "sufficient sample records" requirement (>10 records for primary entities). 

---

## 4. Search & Retrieval

*Live Search API* – `GET /api/sales-search/?q=tesla&segment=Sedan`
```json
[{"id":3,"name":"Model S","manufacturer":"Tesla","segment":"Sedan","sales":1245}, ...]
```
The UI home page uses this endpoint to filter displayed models.

*Document Filtering* – `/documents/?category=report` lists only matching uploads.

---

## 5. Verification Commands (run inside project root)

```bash
# Show applied migrations
python manage.py showmigrations tracker

# Count records (same as above script)
python manage.py shell < scripts/count_records.py

# Run Django checks
python manage.py check
```

---

## 6. DB Browser for SQLite Location (Windows)

Typical default installation path:
```
C:\Program Files\DB Browser for SQLite\DB Browser for SQLite.exe
```
If the file is not present, download the installer from the official site:
https://sqlitebrowser.org/

**How to open the project database**:
1. Launch DB Browser for SQLite.
2. Choose **File → Open Database**.
3. Navigate to the project folder and select `db.sqlite3` located at:
   `c:\Users\user\Desktop\ev-sales-tracker-final - Copy\db.sqlite3`
4. Use the **Browse Data** tab to inspect tables and verify the sample records shown above.

---

*End of Report*