# VoltTrack — Combined DBMS + Full Stack Project Report

## 1. Problem Statement & Objectives
India's electric vehicle (EV) market is expanding rapidly across multiple manufacturers, vehicle segments, and geographic regions, making it difficult to track quarterly sales performance, regional demand, technical specifications, and analyst reports in one place.

**VoltTrack** is a database-driven Full Stack web application built with **Python, Django, SQLite, HTML5, CSS3, and JavaScript (Fetch API)** to:
- Store normalized EV manufacturer, segment, model, regional sales, review, and document data in SQLite (`db.sqlite3`).
- Enforce relational integrity via Primary Keys, Foreign Keys, `UNIQUE`, `NOT NULL`, `DEFAULT`, and `CHECK` constraints.
- Provide full CRUD operations, role-based access control (`viewer`, `editor`, `admin`), file upload/download, session/cookie state management, and asynchronous Fetch API interactions.

---

## 2. System Modules & User Roles

### Application Modules
1. **Authentication & RBAC Module (`tracker/roles.py`, `tracker/views.py`)**: Signup, login, logout, and server-side role enforcement (`@role_required`).
2. **EV Sales & Specification CRUD Module**: View, search, filter, create, update, and delete `EVModel` and `QuarterlySalesRecord` entries.
3. **AJAX / Fetch API Module**: Live debounced search & segment filtering (`/api/sales-search/`) and asynchronous review submission (`/api/sales-data/<pk>/reviews/`).
4. **Document Management Module**: Upload, validate (extension + 10 MB limit), store, and download reports/datasets (`EVDocument`).
5. **Session & Cookie Console**: Track visit counts, recently viewed vehicles, and manage browser cookies (`/session-info/`).

### User Roles
| Role | Permissions |
| :--- | :--- |
| **Viewer** | Read-only access to home, sales data, model details, documents, reviews (submit), and session inspector. |
| **Editor** | All Viewer permissions + Create & Update EV models, regional sales records, and upload documents. |
| **Admin** | All Editor permissions + Delete EV models and uploaded documents. |

---

## 3. Database Design (7 Application Tables)

> Note: Django system tables (`auth_user`, `django_session`, `django_admin_log`, `django_content_type`) are excluded from this count.

### ER Diagram
```mermaid
erDiagram
    MANUFACTURER ||--o{ EV_MODEL : produces
    VEHICLE_SEGMENT ||--o{ EV_MODEL : categorizes
    EV_MODEL ||--o{ QUARTERLY_SALES_RECORD : has_regional_sales
    SALES_REGION ||--o{ QUARTERLY_SALES_RECORD : records_sales
    EV_MODEL ||--o{ VEHICLE_REVIEW : receives
    AUTH_USER ||--o{ VEHICLE_REVIEW : writes
    EV_MODEL ||--o{ EV_DOCUMENT : has_documents
    AUTH_USER ||--o{ EV_DOCUMENT : uploads

    MANUFACTURER {
        int id PK
        string name UK "NOT NULL"
        string country "DEFAULT India"
        int founded_year "CHECK >= 1880"
    }
    VEHICLE_SEGMENT {
        int id PK
        string name UK "NOT NULL"
        text description
        int avg_range_km "CHECK > 0"
    }
    SALES_REGION {
        int id PK
        string name UK "NOT NULL"
        string hub_city "NOT NULL"
        int charging_stations "CHECK >= 0"
    }
    EV_MODEL {
        int id PK
        int manufacturer_id FK "NOT NULL"
        int segment_category_id FK "NULLABLE"
        string name "NOT NULL"
        string segment "NOT NULL"
        string region "NOT NULL"
        int units_sold "CHECK >= 0"
        decimal battery_kwh "CHECK > 0"
        decimal base_price_lakhs "CHECK > 0"
        string yoy_change
        string quarter "DEFAULT Q3 2025"
    }
    QUARTERLY_SALES_RECORD {
        int id PK
        int ev_model_id FK "NOT NULL"
        int sales_region_id FK "NOT NULL"
        string quarter "DEFAULT Q3 2025"
        int units_sold "CHECK >= 0"
        decimal revenue_crores "CHECK >= 0"
    }
    VEHICLE_REVIEW {
        int id PK
        int ev_model_id FK "NOT NULL"
        int author_id FK "NOT NULL"
        int rating "CHECK 1..5"
        text comment "NOT NULL"
        datetime created_at
    }
    EV_DOCUMENT {
        int id PK
        int related_model_id FK "NULLABLE"
        int uploaded_by_id FK "NULLABLE"
        string title "NOT NULL"
        string category "DEFAULT report"
        string file "NOT NULL"
        int file_size "CHECK >= 0"
        int download_count "CHECK >= 0"
        datetime uploaded_at
    }
```

### Relationships & Cardinalities
- **One-to-Many (1:M)**:
  - `Manufacturer` (1) $\rightarrow$ `EVModel` (M)
  - `VehicleSegment` (1) $\rightarrow$ `EVModel` (M)
  - `EVModel` (1) $\rightarrow$ `VehicleReview` (M)
  - `EVModel` (1) $\rightarrow$ `EVDocument` (M)
- **Many-to-Many (M:M) with Junction Table**:
  - `EVModel` (M) $\leftrightarrow$ `SalesRegion` (M) via **`QuarterlySalesRecord`** (storing `quarter`, `units_sold`, `revenue_crores`, and `UNIQUE(ev_model_id, sales_region_id, quarter)`).

### Constraints Summary
- **Primary Keys (`PK`)**: Auto-increment `id` on all 7 tables.
- **Foreign Keys (`FK`)**: `manufacturer_id`, `segment_category_id`, `ev_model_id`, `sales_region_id`, `author_id`, `related_model_id`, `uploaded_by_id`.
- **`UNIQUE` Constraints**: `Manufacturer.name`, `VehicleSegment.name`, `SalesRegion.name`, `UNIQUE(manufacturer_id, name)` on `EVModel`, and `UNIQUE(ev_model_id, sales_region_id, quarter)` on `QuarterlySalesRecord`.
- **`NOT NULL` & `DEFAULT`**: Applied across required attributes (`name`, `country='India'`, `quarter='Q3 2025'`, `units_sold=0`, `rating=5`).
- **`CHECK` Constraints**:
  - `chk_manufacturer_founded_year`: `founded_year >= 1880`
  - `chk_segment_avg_range_gt_zero`: `avg_range_km > 0`
  - `chk_evmodel_units_nonneg`: `units_sold >= 0`
  - `chk_evmodel_battery_positive`: `battery_kwh > 0`
  - `chk_evmodel_price_positive`: `base_price_lakhs > 0`
  - `chk_qsr_units_nonneg`: `units_sold >= 0`
  - `chk_qsr_revenue_nonneg`: `revenue_crores >= 0`
  - `chk_review_rating_1_to_5`: `rating >= 1 AND rating <= 5`

---

## 4. Normalization (1NF, 2NF, 3NF)

1. **First Normal Form (1NF — Atomic Values & No Repeating Groups)**:
   - Initially, storing multiple regions and quarterly numbers in a single comma-separated string inside one row would violate 1NF.
   - By introducing `SalesRegion` and the junction table `QuarterlySalesRecord`, each row stores an atomic `(ev_model_id, sales_region_id, quarter, units_sold, revenue_crores)` tuple with no multi-valued attributes.
2. **Second Normal Form (2NF — No Partial Dependencies on Composite Keys)**:
   - In `QuarterlySalesRecord`, the natural key is `(ev_model_id, sales_region_id, quarter)`. Attributes like `hub_city` and `charging_stations` depend *only* on `sales_region_id`, while `battery_kwh` and `base_price_lakhs` depend *only* on `ev_model_id`.
   - Moving those attributes into `SalesRegion` and `EVModel` ensures every non-key attribute in `QuarterlySalesRecord` (`units_sold`, `revenue_crores`) depends on the *entire* composite key, eliminating update anomalies.
3. **Third Normal Form (3NF — No Transitive Dependencies)**:
   - In `EVModel`, manufacturer details (`country`, `founded_year`) depend on `manufacturer_id`, not on `EVModel.id`. Likewise, segment metadata (`description`, `avg_range_km`) depends on `segment_category_id`.
   - Separating `Manufacturer` and `VehicleSegment` into their own tables removes transitive dependencies, preventing insertion/deletion anomalies (e.g., we can add a new `VehicleSegment` or `Manufacturer` before any `EVModel` exists, and deleting a model does not lose manufacturer metadata).

---

## 5. SQL Queries for DB Browser for SQLite
All 12 required queries (`SELECT`, `WHERE`, `ORDER BY / DISTINCT`, Aggregates, `GROUP BY`, `HAVING`, `INNER JOIN`, 3-Table `JOIN`, `LEFT JOIN`, `Subquery`, `INSERT`, `UPDATE / DELETE`) are documented and ready to run in `docs/sql_queries.sql`.
