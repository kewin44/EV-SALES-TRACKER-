import os
import json
import subprocess
from datetime import datetime
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.db.models import Sum, Avg, Count, Q
from .models import (
    Manufacturer, VehicleSegment, SalesRegion,
    EVModel, QuarterlySalesRecord, VehicleReview, EVDocument, UserProfile
)
from .forms import (
    EVModelForm, ManufacturerForm, SignupForm, LoginForm,
    EVDocumentUploadForm, QuarterlySalesRecordForm, VehicleReviewForm,
    ProfileImageForm, ProfileInfoForm
)
from .roles import (
    role_required, login_required_with_message,
    get_user_role, assign_role, has_role,
)


# =====================================================================
# Authentication Views: Signup, Login, Logout
# =====================================================================

def user_signup(request):
    """
    User Registration — creates a new user and assigns a role (Group).
    """
    if request.user.is_authenticated:
        return redirect('tracker:home')

    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            role = form.cleaned_data['role']
            assign_role(user, role)
            login(request, user)
            messages.success(request, f'Welcome, {user.username}! Account created with role: {role}.')
            return redirect('tracker:home')
    else:
        form = SignupForm()

    return render(request, 'tracker/signup.html', {'form': form})


def user_login(request):
    """
    User Login — authenticates and starts a session.
    """
    if request.user.is_authenticated:
        return redirect('tracker:home')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                role = get_user_role(user)
                messages.success(request, f'Welcome back, {user.username}! Logged in as {role}.')
                next_url = request.GET.get('next', 'tracker:home')
                return redirect(next_url)
            else:
                messages.error(request, 'Invalid username or password.')
    else:
        form = LoginForm()

    return render(request, 'tracker/login.html', {'form': form})


def user_logout(request):
    """
    User Logout — ends the session.
    """
    if request.method == 'POST':
        logout(request)
        messages.success(request, 'You have been logged out successfully.')
    return redirect('tracker:login')


# =====================================================================
# READ Operations — accessible to all logged-in users (viewer+)
# =====================================================================

@login_required_with_message
def home(request):
    """
    Home page — market overview and project introduction.
    Accessible to: viewer, editor, admin (any logged-in user).
    Demonstrates session tracking (visit counter) and cookie storage (last visit timestamp).
    """
    # 1. Session Tracking: Increment visit counter
    visit_count = request.session.get('visit_count', 0) + 1
    request.session['visit_count'] = visit_count
    request.session['last_page'] = 'Home Overview'

    # 2. Cookie Reading: Read previous visit time before overwriting
    previous_visit = request.COOKIES.get('last_visit_time', None)

    total_models = EVModel.objects.count()
    manufacturer_count = Manufacturer.objects.count()
    ev_models = EVModel.objects.select_related('manufacturer').all()

    aggregate_data = EVModel.objects.aggregate(total_units=Sum('units_sold'))
    total_units = aggregate_data['total_units'] or 0

    growth_values = []
    for m in ev_models:
        change = m.yoy_change.strip().replace('%', '').replace('+', '')
        try:
            growth_values.append(int(change))
        except ValueError:
            pass
    avg_growth = round(sum(growth_values) / len(growth_values)) if growth_values else 0

    regions = set()
    for m in ev_models:
        for part in m.region.replace('&', ',').split(','):
            if part.strip():
                regions.add(part.strip())
    region_count = len(regions)

    top_model = ev_models.first()
    user_role = get_user_role(request.user)
    document_count = EVDocument.objects.count()

    context = {
        'page_title': 'VoltTrack — Electric Vehicle Sales Tracker',
        'hero_stat': f'{total_units:,}',
        'hero_label': 'EV units sold in Q3 2025 across tracked manufacturers.',
        'manufacturer_count': manufacturer_count,
        'avg_growth': f'{avg_growth}%',
        'region_count': region_count,
        'total_models': total_models,
        'top_model': top_model,
        'document_count': document_count,
        'current_year': datetime.now().year,
        'user_role': user_role,
        'session_visit_count': visit_count,
        'previous_visit_cookie': previous_visit,
        'quick_facts': [
            {'label': 'Fastest-growing segment', 'value': 'compact SUVs, up 96% year over year.'},
            {'label': 'Best-selling model', 'value': f'{top_model}, leading sales.' if top_model else 'N/A'},
            {'label': 'Newest entrant tracked', 'value': 'BYD Atto 3, added Q2 2024.'},
            {'label': 'Sales Reports & Files', 'value': f'{document_count} downloadable reports available.'},
        ],
        'site_features': [
            'A full sales data table with CRUD actions (Create, Read, Update, Delete)',
            'File Uploading & Downloading for quarterly reports, spec sheets, and datasets',
            'User authentication with Role-Based Access Control: Viewer, Editor, Admin',
            'Session tracking & Browser Cookie storage for personalized state',
        ],
    }

    # 3. Cookie Writing: Set the current visit timestamp in a cookie (valid for 30 days)
    response = render(request, 'tracker/index.html', context)
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    response.set_cookie('last_visit_time', now_str, max_age=30 * 24 * 60 * 60)
    return response


@login_required_with_message
def dashboard(request):
    """
    Analytics Dashboard — live database-driven EV market KPIs, regional
    revenue, manufacturer/segment breakdowns, top models, and activity feed.
    Accessible to: viewer, editor, admin (any logged-in user).
    """
    request.session['last_page'] = 'Analytics Dashboard'
    previous_visit = request.COOKIES.get('last_visit_time', None)

    ev_models = EVModel.objects.select_related('manufacturer', 'segment_category').all()
    total_models = ev_models.count()
    manufacturer_count = Manufacturer.objects.count()
    segment_count = VehicleSegment.objects.count()

    aggregate_data = EVModel.objects.aggregate(total_units=Sum('units_sold'))
    total_units = aggregate_data['total_units'] or 0

    growth_values = []
    for m in ev_models:
        change = m.yoy_change.strip().replace('%', '').replace('+', '')
        try:
            growth_values.append(int(change))
        except ValueError:
            pass
    avg_growth = round(sum(growth_values) / len(growth_values)) if growth_values else 0

    # Manufacturer breakdown for horizontal bar chart
    mfg_rows = (
        Manufacturer.objects
        .annotate(
            total_units=Sum('models__units_sold'),
            model_count=Count('models'),
        )
        .order_by('-total_units', 'name')
    )
    max_mfg_units = max((r.total_units or 0 for r in mfg_rows), default=0)
    manufacturer_breakdown = []
    for idx, row in enumerate(mfg_rows):
        units = row.total_units or 0
        if units == 0 and row.model_count == 0:
            continue
        share_pct = round((units / total_units) * 100, 1) if total_units else 0
        bar_pct = round((units / max_mfg_units) * 100) if max_mfg_units else 0
        manufacturer_breakdown.append({
            'name': row.name,
            'country': row.country,
            'units': units,
            'model_count': row.model_count,
            'share_pct': share_pct,
            'bar_pct': max(bar_pct, 4) if units > 0 else 0,
            'is_leader': idx == 0 and units > 0,
        })

    # Segment breakdown
    seg_rows = (
        EVModel.objects
        .values('segment')
        .annotate(total_units=Sum('units_sold'), model_count=Count('id'))
        .order_by('-total_units', 'segment')
    )
    max_seg_units = max((r['total_units'] or 0 for r in seg_rows), default=0)
    segment_breakdown = []
    for idx, row in enumerate(seg_rows):
        units = row['total_units'] or 0
        share_pct = round((units / total_units) * 100, 1) if total_units else 0
        bar_pct = round((units / max_seg_units) * 100) if max_seg_units else 0
        segment_breakdown.append({
            'name': row['segment'],
            'units': units,
            'model_count': row['model_count'],
            'share_pct': share_pct,
            'bar_pct': max(bar_pct, 4) if units > 0 else 0,
            'is_leader': idx == 0 and units > 0,
        })

    # Regional breakdown from QuarterlySalesRecord + SalesRegion
    region_rows = (
        SalesRegion.objects
        .annotate(
            total_units=Sum('quarterly_records__units_sold'),
            total_revenue=Sum('quarterly_records__revenue_crores'),
        )
        .order_by('-total_units', 'name')
    )
    total_region_units = sum((r.total_units or 0) for r in region_rows)
    max_region_units = max((r.total_units or 0 for r in region_rows), default=0)
    total_revenue_crores = sum((float(r.total_revenue or 0) for r in region_rows))
    region_breakdown = []
    for idx, row in enumerate(region_rows):
        units = row.total_units or 0
        rev = float(row.total_revenue or 0)
        share_pct = round((units / total_region_units) * 100, 1) if total_region_units else 0
        bar_pct = round((units / max_region_units) * 100) if max_region_units else 0
        region_breakdown.append({
            'name': row.name,
            'hub_city': row.hub_city,
            'charging_stations': row.charging_stations,
            'units': units,
            'revenue_crores': round(rev, 1),
            'share_pct': share_pct,
            'bar_pct': max(bar_pct, 4) if units > 0 else 0,
            'is_leader': idx == 0 and units > 0,
        })

    regions_from_models = set()
    for m in ev_models:
        for part in m.region.replace('&', ',').split(','):
            if part.strip():
                regions_from_models.add(part.strip())
    region_count = SalesRegion.objects.count() or len(regions_from_models)

    top_models = ev_models[:6]
    top_model = ev_models.first()
    user_role = get_user_role(request.user)

    doc_stats = EVDocument.objects.aggregate(
        doc_count=Count('id'),
        total_downloads=Sum('download_count'),
    )
    document_count = doc_stats['doc_count'] or 0
    total_downloads = doc_stats['total_downloads'] or 0
    recent_documents = EVDocument.objects.select_related('uploaded_by', 'related_model')[:3]

    review_stats = VehicleReview.objects.aggregate(
        review_count=Count('id'),
        avg_rating=Avg('rating'),
    )
    review_count = review_stats['review_count'] or 0
    avg_rating = round(review_stats['avg_rating'], 1) if review_stats['avg_rating'] else None
    recent_reviews = VehicleReview.objects.select_related('ev_model__manufacturer', 'author')[:3]

    context = {
        'page_title': 'Dashboard — VoltTrack EV Sales Tracker',
        'hero_stat': f'{total_units:,}',
        'hero_label': 'EV units sold across tracked manufacturers',
        'total_units': total_units,
        'manufacturer_count': manufacturer_count,
        'segment_count': segment_count or len(segment_breakdown),
        'avg_growth': f'+{avg_growth}%' if avg_growth > 0 else f'{avg_growth}%',
        'region_count': region_count,
        'total_models': total_models,
        'top_model': top_model,
        'top_models': top_models,
        'manufacturer_breakdown': manufacturer_breakdown,
        'segment_breakdown': segment_breakdown,
        'region_breakdown': region_breakdown,
        'total_revenue_crores': round(total_revenue_crores, 1),
        'document_count': document_count,
        'total_downloads': total_downloads,
        'recent_documents': recent_documents,
        'review_count': review_count,
        'avg_rating': avg_rating,
        'recent_reviews': recent_reviews,
        'current_year': datetime.now().year,
        'user_role': user_role,
        'session_visit_count': request.session.get('visit_count', 1),
        'previous_visit_cookie': previous_visit,
    }

    return render(request, 'tracker/dashboard.html', context)


@login_required_with_message
def sales_data(request):
    """
    Sales data page — READ operation with filtering/search.
    Accessible to: viewer, editor, admin (any logged-in user).
    Saves last search query and filter preferences in session.
    """
    query = request.GET.get('q', '').strip()
    segment_filter = request.GET.get('segment', '').strip()

    # Track in session
    if query:
        request.session['last_search_query'] = query
    if segment_filter:
        request.session['last_selected_segment'] = segment_filter
    request.session['last_page'] = 'Sales Data Table'

    ev_models = EVModel.objects.select_related('manufacturer').all()

    if query:
        ev_models = ev_models.filter(
            Q(name__icontains=query) | Q(manufacturer__name__icontains=query)
        )

    if segment_filter:
        ev_models = ev_models.filter(segment__iexact=segment_filter)

    top_three = EVModel.objects.select_related('manufacturer').all()[:3]
    segments = EVModel.objects.values_list('segment', flat=True).distinct()
    latest_quarter = EVModel.objects.first().quarter if EVModel.objects.exists() else 'Q3 2025'

    user_role = get_user_role(request.user)

    context = {
        'page_title': 'Sales Data — VoltTrack',
        'report_quarter': latest_quarter,
        'ev_models': ev_models,
        'top_three': top_three,
        'total_records': ev_models.count(),
        'query': query,
        'selected_segment': segment_filter,
        'segments': segments,
        'user_role': user_role,
        'can_edit': has_role(request.user, 'editor'),
        'can_delete': has_role(request.user, 'admin'),
        'saved_query': request.session.get('last_search_query', ''),
        'saved_segment': request.session.get('last_selected_segment', ''),
        'reading_notes': [
            {'term': 'YoY change', 'definition': f'compares {latest_quarter} against the same quarter last year.'},
            {'term': 'Region', 'definition': "reflects where each model's sales are concentrated."},
            {'term': 'new', 'definition': 'Models launched recently with no prior-year comparison figure.'},
            {'term': 'Roles', 'definition': 'Viewer = read only, Editor = create/edit, Admin = full access.'},
            {'term': 'Session', 'definition': 'Remembers your filter history and recently inspected vehicles.'},
        ],
    }
    return render(request, 'tracker/sales_data.html', context)


@login_required_with_message
def model_detail(request, pk):
    """
    Detail page for a single EV model.
    Accessible to: viewer, editor, admin (any logged-in user).
    Stores this model in the user's session under 'recently_viewed' (FIFO, capped at 6).
    """
    ev = get_object_or_404(EVModel.objects.select_related('manufacturer'), pk=pk)

    # Session storage: Store recently viewed EV models
    recently_viewed = request.session.get('recently_viewed', [])
    # Remove duplicates
    recently_viewed = [item for item in recently_viewed if item.get('id') != ev.id]
    # Prepend new item
    recently_viewed.insert(0, {
        'id': ev.id,
        'name': ev.name,
        'manufacturer': ev.manufacturer.name,
        'segment': ev.segment,
        'units_sold': ev.units_sold,
        'viewed_at': datetime.now().strftime('%H:%M:%S'),
    })
    request.session['recently_viewed'] = recently_viewed[:6]
    request.session['last_page'] = f'Model: {ev.manufacturer.name} {ev.name}'
    request.session.modified = True

    quarterly_records = ev.quarterly_records.select_related('sales_region').all()
    reviews = ev.reviews.select_related('author').all()
    avg_rating = reviews.aggregate(avg=Avg('rating'))['avg']

    context = {
        'ev': ev,
        'can_edit': has_role(request.user, 'editor'),
        'can_delete': has_role(request.user, 'admin'),
        'quarterly_records': quarterly_records,
        'reviews': reviews,
        'avg_rating': round(avg_rating, 1) if avg_rating else None,
        'review_form': VehicleReviewForm(),
    }
    return render(request, 'tracker/model_detail.html', context)


# =====================================================================
# CREATE Operation — requires 'editor' role or higher
# =====================================================================

@role_required('editor')
def model_create(request):
    """
    Add a new EV model record.
    Accessible to: editor, admin.
    """
    if request.method == 'POST':
        form = EVModelForm(request.POST)
        if form.is_valid():
            new_model = form.save()
            messages.success(request, f'Successfully created "{new_model.manufacturer.name} {new_model.name}"!')
            return redirect('tracker:sales_data')
    else:
        form = EVModelForm()

    return render(request, 'tracker/model_form.html', {
        'form': form,
        'action_title': 'Add New Electric Vehicle Model',
        'button_text': 'Create EV Record',
    })


# =====================================================================
# UPDATE Operation — requires 'editor' role or higher
# =====================================================================

@role_required('editor')
def model_update(request, pk):
    """
    Edit an existing EV model record.
    Accessible to: editor, admin.
    """
    ev = get_object_or_404(EVModel, pk=pk)
    if request.method == 'POST':
        form = EVModelForm(request.POST, instance=ev)
        if form.is_valid():
            updated_model = form.save()
            messages.success(request, f'Successfully updated "{updated_model.manufacturer.name} {updated_model.name}"!')
            return redirect('tracker:sales_data')
    else:
        form = EVModelForm(instance=ev)

    return render(request, 'tracker/model_form.html', {
        'form': form,
        'ev': ev,
        'action_title': f'Edit {ev.manufacturer.name} {ev.name}',
        'button_text': 'Save Changes',
    })


# =====================================================================
# DELETE Operation — requires 'admin' role
# =====================================================================

@role_required('admin')
def model_delete(request, pk):
    """
    Delete an EV model record.
    Accessible to: admin only.
    """
    ev = get_object_or_404(EVModel, pk=pk)
    if request.method == 'POST':
        model_name = f"{ev.manufacturer.name} {ev.name}"
        ev.delete()
        messages.success(request, f'Successfully deleted "{model_name}".')
        return redirect('tracker:sales_data')

    return render(request, 'tracker/model_confirm_delete.html', {'ev': ev})


# =====================================================================
# FILE UPLOADING & DOWNLOADING (Reports, Datasets, Spec Sheets)
# =====================================================================

@login_required_with_message
def document_list(request):
    """
    List and filter all uploaded reports, datasets, and documents.
    All authenticated users (Viewer, Editor, Admin) can browse & download.
    Editors and Admins can also upload new documents directly on this page.
    """
    category_filter = request.GET.get('category', '').strip()
    query = request.GET.get('q', '').strip()

    documents = EVDocument.objects.select_related('uploaded_by').all()

    if category_filter:
        documents = documents.filter(category=category_filter)
    if query:
        documents = documents.filter(
            Q(title__icontains=query) | Q(description__icontains=query)
        )

    # Upload form for authorized users (Editor & Admin)
    can_upload = has_role(request.user, 'editor')
    upload_form = EVDocumentUploadForm() if can_upload else None

    categories = EVDocument.CATEGORY_CHOICES

    context = {
        'page_title': 'Reports & Files — VoltTrack',
        'documents': documents,
        'upload_form': upload_form,
        'can_upload': can_upload,
        'can_delete': has_role(request.user, 'admin'),
        'categories': categories,
        'selected_category': category_filter,
        'query': query,
        'total_docs': documents.count(),
    }
    return render(request, 'tracker/documents.html', context)


@role_required('editor')
def document_upload(request):
    """
    Handles file upload via request.FILES with validation.
    Accessible to: Editor, Admin.
    """
    if request.method == 'POST':
        form = EVDocumentUploadForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.uploaded_by = request.user
            doc.file_size = request.FILES['file'].size
            doc.save()
            messages.success(request, f'File "{doc.title}" uploaded successfully!')
            return redirect('tracker:document_list')
        else:
            messages.error(request, 'Upload failed. Please check the error messages below.')
            # If form is invalid, re-render documents list with errors
            documents = EVDocument.objects.select_related('uploaded_by').all()
            return render(request, 'tracker/documents.html', {
                'page_title': 'Reports & Files — VoltTrack',
                'documents': documents,
                'upload_form': form,
                'can_upload': True,
                'can_delete': has_role(request.user, 'admin'),
                'categories': EVDocument.CATEGORY_CHOICES,
                'total_docs': documents.count(),
            })

    return redirect('tracker:document_list')


@login_required_with_message
def document_download(request, pk):
    """
    Direct File Download view.
    Increments download count and serves the file with Content-Disposition: attachment.
    Accessible to: All authenticated users (Viewer, Editor, Admin).
    """
    doc = get_object_or_404(EVDocument, pk=pk)

    if not doc.file or not os.path.exists(doc.file.path):
        raise Http404("The requested file was not found on the server.")

    # Increment download analytics
    doc.download_count += 1
    doc.save(update_fields=['download_count'])

    # Serve file as attachment (triggers browser download prompt)
    response = FileResponse(
        open(doc.file.path, 'rb'),
        as_attachment=True,
        filename=doc.filename_only()
    )
    return response


@role_required('admin')
def document_delete(request, pk):
    """
    Delete an uploaded document and remove its physical file from disk.
    Accessible to: Admin only.
    """
    doc = get_object_or_404(EVDocument, pk=pk)

    if request.method == 'POST':
        title = doc.title
        # Delete file from disk
        if doc.file and os.path.isfile(doc.file.path):
            try:
                os.remove(doc.file.path)
            except OSError:
                pass

        doc.delete()
        messages.success(request, f'Document "{title}" was deleted permanently.')

    return redirect('tracker:document_list')


# =====================================================================
# About & Contact — public page (no login required)
# =====================================================================

def about(request):
    """About & Contact page — project info and feedback form."""
    manufacturer_count = Manufacturer.objects.count()
    model_count = EVModel.objects.count()
    segments = EVModel.objects.values_list('segment', flat=True).distinct()

    context = {
        'page_title': 'About & Contact — VoltTrack',
        'manufacturer_count': manufacturer_count,
        'model_count': model_count,
        'segment_count': segments.count(),
        'tracking_highlights': [
            f'{manufacturer_count} manufacturers active in the Indian EV market',
            f'{model_count} models across {segments.count()} vehicle segments',
            'Six quarters of data, from Q1 2024 to Q3 2025',
            'Four broad sales regions: North, South, East, and West',
        ],
        'contact_info': {
            'org': 'VoltTrack Project',
            'department': 'Web Technologies Lab',
            'location': 'Bengaluru, Karnataka, India',
            'email': 'hello@volttrack.example',
        },
        'topic_choices': [
            {'value': 'correction', 'label': 'Data correction'},
            {'value': 'addition', 'label': 'Add a manufacturer or model'},
            {'value': 'general', 'label': 'General feedback'},
            {'value': 'other', 'label': 'Something else'},
        ],
    }
    return render(request, 'tracker/about.html', context)


# =====================================================================
# SESSION & COOKIE MANAGEMENT VIEWS
# =====================================================================

@login_required_with_message
def session_info(request):
    """
    Session & Cookie Dashboard — inspect active session data, session expiry,
    and all active browser cookies. Also allows user to clear session and manage cookies.
    Accessible to: viewer, editor, admin (any logged-in user).
    """
    # 1. Inspect Session Data
    session_items = dict(request.session.items())
    session_key = request.session.session_key or 'Not yet assigned (will create on first save)'
    expiry_age = request.session.get_expiry_age()
    expiry_date = request.session.get_expiry_date()

    # 2. Inspect Cookies
    cookies_data = dict(request.COOKIES)

    # 3. Session Engine Config
    session_engine = getattr(settings, 'SESSION_ENGINE', 'django.contrib.sessions.backends.db')
    session_cookie_age = getattr(settings, 'SESSION_COOKIE_AGE', 1209600)

    context = {
        'page_title': 'Session & Cookie Inspector — VoltTrack',
        'session_items': session_items,
        'session_key': session_key,
        'expiry_age': expiry_age,
        'expiry_date': expiry_date,
        'session_engine': session_engine,
        'session_cookie_age': session_cookie_age,
        'cookies_data': cookies_data,
        'user_role': get_user_role(request.user),
    }
    return render(request, 'tracker/session_info.html', context)


@login_required_with_message
def session_clear(request):
    """
    Clears the current session data (flushes session store).
    Re-logs in the user or retains authentication while resetting custom session keys.
    """
    if request.method == 'POST':
        # Preserve user id across custom key flush
        user = request.user
        request.session.flush()
        # Re-login so the user session stays active for auth
        login(request, user)
        # Re-initialize basic counter
        request.session['visit_count'] = 1
        request.session['last_page'] = 'Session Reset'
        messages.success(request, 'Session data has been cleared and reset successfully.')
    return redirect('tracker:session_info')


@login_required_with_message
def set_custom_cookie(request):
    """
    Sets a custom cookie from a form submission.
    """
    if request.method == 'POST':
        cookie_key = request.POST.get('cookie_key', '').strip()
        cookie_value = request.POST.get('cookie_value', '').strip()
        cookie_days = request.POST.get('cookie_days', '7').strip()

        try:
            days = max(1, int(cookie_days))
        except ValueError:
            days = 7

        if cookie_key:
            response = redirect('tracker:session_info')
            response.set_cookie(
                cookie_key,
                cookie_value,
                max_age=days * 24 * 60 * 60,
                samesite='Lax'
            )
            messages.success(request, f'Cookie "{cookie_key}" set successfully for {days} day(s).')
            return response
        else:
            messages.error(request, 'Cookie key cannot be empty.')

    return redirect('tracker:session_info')


@login_required_with_message
def delete_custom_cookie(request):
    """
    Deletes a specified cookie by name.
    """
    if request.method == 'POST':
        cookie_key = request.POST.get('cookie_key', '').strip()
        if cookie_key:
            response = redirect('tracker:session_info')
            response.delete_cookie(cookie_key)
            messages.success(request, f'Cookie "{cookie_key}" was deleted successfully.')
            return response
        else:
            messages.error(request, 'No cookie key specified for deletion.')

    return redirect('tracker:session_info')


# =====================================================================
# AJAX / FETCH API VIEWS & REGIONAL SALES JUNCTION
# =====================================================================

@login_required_with_message
def api_sales_search(request):
    """
    AJAX GET endpoint returning filtered EVModel records as JSON.
    Used by the live Fetch API search & filter bar on the Sales Data page.
    """
    query = request.GET.get('q', '').strip()
    segment_filter = request.GET.get('segment', '').strip()

    if query:
        request.session['last_search_query'] = query
    if segment_filter:
        request.session['last_selected_segment'] = segment_filter

    ev_models = EVModel.objects.select_related('manufacturer', 'segment_category').all()
    if query:
        ev_models = ev_models.filter(
            Q(name__icontains=query) | Q(manufacturer__name__icontains=query)
        )
    if segment_filter:
        ev_models = ev_models.filter(segment__iexact=segment_filter)

    can_edit = has_role(request.user, 'editor')
    can_delete = has_role(request.user, 'admin')

    results = []
    for ev in ev_models:
        results.append({
            'id': ev.pk,
            'manufacturer': ev.manufacturer.name,
            'name': ev.name,
            'segment': ev.segment,
            'region': ev.region,
            'units_sold': ev.units_sold,
            'units_formatted': f'{ev.units_sold:,}',
            'yoy_change': ev.yoy_change,
            'battery_kwh': str(ev.battery_kwh),
            'base_price_lakhs': str(ev.base_price_lakhs),
            'detail_url': reverse('tracker:model_detail', args=[ev.pk]),
            'edit_url': reverse('tracker:model_update', args=[ev.pk]) if can_edit else None,
            'delete_url': reverse('tracker:model_delete', args=[ev.pk]) if can_delete else None,
        })

    return JsonResponse({
        'status': 'ok',
        'count': len(results),
        'can_edit': can_edit,
        'can_delete': can_delete,
        'results': results,
    })


@login_required_with_message
def api_add_review(request, pk):
    """
    AJAX POST endpoint to submit a VehicleReview (rating 1-5 + comment) via Fetch API.
    Returns JSON with the newly created review and updated average rating.
    """
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'POST method required.'}, status=405)

    ev = get_object_or_404(EVModel, pk=pk)

    try:
        payload = json.loads(request.body.decode('utf-8')) if request.content_type == 'application/json' else request.POST
    except (json.JSONDecodeError, UnicodeDecodeError):
        payload = request.POST

    form = VehicleReviewForm(payload)
    if form.is_valid():
        review = form.save(commit=False)
        review.ev_model = ev
        review.author = request.user
        review.save()

        stats = ev.reviews.aggregate(avg=Avg('rating'), total=Count('id'))
        return JsonResponse({
            'status': 'ok',
            'review': {
                'id': review.pk,
                'author': request.user.username,
                'rating': review.rating,
                'comment': review.comment,
                'created_at': review.created_at.strftime('%b %d, %Y %H:%M'),
            },
            'avg_rating': round(stats['avg'], 1) if stats['avg'] else review.rating,
            'review_count': stats['total'],
        }, status=201)

    return JsonResponse({
        'status': 'error',
        'errors': form.errors,
    }, status=400)


@role_required('editor')
def regional_sales_create(request):
    """
    Create a QuarterlySalesRecord linking an EVModel and a SalesRegion (M2M junction).
    Accessible to: editor, admin.
    """
    if request.method == 'POST':
        form = QuarterlySalesRecordForm(request.POST)
        if form.is_valid():
            record = form.save()
            messages.success(
                request,
                f'Added regional sales for {record.ev_model} in {record.sales_region} ({record.quarter}).'
            )
            return redirect('tracker:model_detail', pk=record.ev_model.pk)
    else:
        initial = {}
        model_id = request.GET.get('model')
        if model_id:
            initial['ev_model'] = model_id
        form = QuarterlySalesRecordForm(initial=initial)

    return render(request, 'tracker/model_form.html', {
        'form': form,
        'action_title': 'Add Regional Quarterly Sales Record',
        'button_text': 'Save Regional Record',
    })


# =====================================================================
# USER PROFILE & AVATAR MANAGEMENT
# =====================================================================

def _optimize_avatar_image(image_path):
    """
    Auto-orient (EXIF) and downscale oversized profile images to max 600x600px
    so avatars load quickly without wasting disk space.
    """
    try:
        from PIL import Image, ImageOps
        with Image.open(image_path) as img:
            if getattr(img, 'is_animated', False):
                return
            img = ImageOps.exif_transpose(img)
            if img.width > 600 or img.height > 600:
                img.thumbnail((600, 600), Image.Resampling.LANCZOS)
                img.save(image_path, optimize=True)
    except Exception:
        pass


def _get_avatar_metadata(profile):
    """Return display-friendly file metadata for an uploaded avatar, or None."""
    if not profile.has_avatar:
        return None
    try:
        path = profile.avatar.path
        if not os.path.isfile(path):
            return None
        size_bytes = os.path.getsize(path)
        size_label = (
            f"{round(size_bytes / 1024, 1)} KB"
            if size_bytes < 1024 * 1024
            else f"{round(size_bytes / (1024 * 1024), 2)} MB"
        )
        dimensions = None
        try:
            from PIL import Image
            with Image.open(path) as img:
                dimensions = f"{img.width} × {img.height} px"
        except Exception:
            pass
        return {
            'filename': os.path.basename(profile.avatar.name),
            'size': size_label,
            'dimensions': dimensions,
        }
    except (ValueError, OSError):
        return None


@login_required_with_message
def profile_view(request):
    """
    User Profile & Avatar Management page.
    Supports uploading/replacing a profile image and updating account info & bio.
    """
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    avatar_form = ProfileImageForm(instance=profile)
    info_form = ProfileInfoForm(initial={
        'first_name': request.user.first_name,
        'last_name': request.user.last_name,
        'email': request.user.email,
        'bio': profile.bio,
    })

    if request.method == 'POST':
        action = request.POST.get('action', 'upload_avatar')

        if action == 'upload_avatar':
            old_avatar_path = None
            if profile.has_avatar:
                try:
                    old_avatar_path = profile.avatar.path
                except ValueError:
                    old_avatar_path = None

            avatar_form = ProfileImageForm(request.POST, request.FILES, instance=profile)
            if avatar_form.is_valid():
                updated_profile = avatar_form.save()
                try:
                    new_path = updated_profile.avatar.path
                except ValueError:
                    new_path = None

                if old_avatar_path and new_path and old_avatar_path != new_path:
                    if os.path.isfile(old_avatar_path):
                        try:
                            os.remove(old_avatar_path)
                        except OSError:
                            pass

                if new_path and os.path.isfile(new_path):
                    _optimize_avatar_image(new_path)

                messages.success(request, 'Your profile photo has been updated!')
                return redirect('tracker:profile')
            else:
                messages.error(request, 'Could not upload profile photo. Please check the errors below.')

        elif action == 'update_info':
            info_form = ProfileInfoForm(request.POST)
            if info_form.is_valid():
                request.user.first_name = info_form.cleaned_data['first_name'].strip()
                request.user.last_name = info_form.cleaned_data['last_name'].strip()
                request.user.email = info_form.cleaned_data['email'].strip()
                request.user.save(update_fields=['first_name', 'last_name', 'email'])

                profile.bio = info_form.cleaned_data['bio'].strip()
                profile.save(update_fields=['bio', 'updated_at'])

                messages.success(request, 'Profile details updated successfully!')
                return redirect('tracker:profile')
            else:
                messages.error(request, 'Please fix the errors in your profile details.')

    request.session['last_page'] = 'User Profile'

    context = {
        'page_title': 'My Profile — VoltTrack',
        'profile': profile,
        'avatar_form': avatar_form,
        'info_form': info_form,
        'avatar_meta': _get_avatar_metadata(profile),
        'reviews_count': request.user.ev_reviews.count(),
        'docs_count': request.user.uploaded_documents.count(),
    }
    return render(request, 'tracker/profile.html', context)


@login_required_with_message
def profile_remove_avatar(request):
    """Remove the current user's profile image from disk and database."""
    if request.method == 'POST':
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        if profile.has_avatar:
            profile.delete_avatar_file()
            profile.avatar = None
            profile.save(update_fields=['avatar', 'updated_at'])
            messages.success(request, 'Your profile photo has been removed.')
        else:
            messages.info(request, 'You do not have a profile photo to remove.')
    return redirect('tracker:profile')


# =====================================================================
# GIT VERSION CONTROL INSPECTOR & SNAPSHOT COMMITS
# =====================================================================

def _run_git(args):
    """Run a read/write git command safely inside BASE_DIR."""
    try:
        return subprocess.run(
            ['git', *args],
            cwd=str(settings.BASE_DIR),
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def _parse_git_status_line(line):
    """Parse a single `git status --porcelain` line into display metadata."""
    code = line[:2]
    path = line[3:].strip()
    if code == '??':
        return {'code': '??', 'label': 'Untracked', 'badge': 'vc-untracked', 'path': path}
    if 'A' in code:
        return {'code': code.strip(), 'label': 'Added', 'badge': 'vc-added', 'path': path}
    if 'D' in code:
        return {'code': code.strip(), 'label': 'Deleted', 'badge': 'vc-deleted', 'path': path}
    if 'R' in code:
        return {'code': code.strip(), 'label': 'Renamed', 'badge': 'vc-modified', 'path': path}
    return {'code': code.strip() or 'M', 'label': 'Modified', 'badge': 'vc-modified', 'path': path}


@role_required('editor')
def version_control(request):
    """
    Git Version Control Dashboard — displays current branch, commit history,
    working tree status, and allows Admins to create snapshot commits.
    Accessible to: editor and admin only (hidden/blocked for viewer).
    """
    request.session['last_page'] = 'Version Control'

    git_available = False
    current_branch = 'N/A'
    total_commits = 0
    head_short = '—'
    branches = []
    commits = []
    changed_files = []

    branch_res = _run_git(['rev-parse', '--abbrev-ref', 'HEAD'])
    if branch_res is not None and branch_res.returncode == 0:
        git_available = True
        current_branch = branch_res.stdout.strip()

        head_res = _run_git(['rev-parse', '--short', 'HEAD'])
        if head_res and head_res.returncode == 0:
            head_short = head_res.stdout.strip()

        count_res = _run_git(['rev-list', '--count', 'HEAD'])
        if count_res and count_res.returncode == 0:
            try:
                total_commits = int(count_res.stdout.strip())
            except ValueError:
                total_commits = 0

        branches_res = _run_git(['branch', '--format=%(refname:short)|%(HEAD)'])
        if branches_res and branches_res.returncode == 0:
            for row in branches_res.stdout.splitlines():
                if '|' in row:
                    name, head_flag = row.split('|', 1)
                    branches.append({'name': name.strip(), 'is_current': head_flag.strip() == '*'})

        log_res = _run_git([
            'log', '-n', '20',
            '--pretty=format:%h%x1f%H%x1f%an%x1f%ar%x1f%ad%x1f%s',
            '--date=short',
        ])
        if log_res and log_res.returncode == 0 and log_res.stdout.strip():
            for row in log_res.stdout.splitlines():
                parts = row.split('\x1f')
                if len(parts) == 6:
                    commits.append({
                        'short_hash': parts[0],
                        'full_hash': parts[1],
                        'author': parts[2],
                        'relative_date': parts[3],
                        'date': parts[4],
                        'subject': parts[5],
                    })

        status_res = _run_git(['status', '--porcelain'])
        if status_res and status_res.returncode == 0:
            for row in status_res.stdout.splitlines():
                if row.strip():
                    changed_files.append(_parse_git_status_line(row))
    else:
        # Check if git is initialized with no commits yet
        status_res = _run_git(['status', '--porcelain'])
        if status_res is not None and status_res.returncode == 0:
            git_available = True
            current_branch = 'main (no commits yet)'
            for row in status_res.stdout.splitlines():
                if row.strip():
                    changed_files.append(_parse_git_status_line(row))

    context = {
        'page_title': 'Version Control — VoltTrack',
        'git_available': git_available,
        'current_branch': current_branch,
        'head_short': head_short,
        'total_commits': total_commits,
        'branches': branches,
        'commits': commits,
        'changed_files': changed_files,
        'is_clean': len(changed_files) == 0,
        'can_commit': has_role(request.user, 'admin'),
    }
    return render(request, 'tracker/version_control.html', context)


@role_required('admin')
def version_control_commit(request):
    """
    Stage all changes and create a Git commit from the web UI.
    Accessible to: admin only.
    """
    if request.method == 'POST':
        commit_message = request.POST.get('commit_message', '').strip()
        if not commit_message:
            messages.error(request, 'Please enter a commit message.')
            return redirect('tracker:version_control')

        if len(commit_message) > 120:
            commit_message = commit_message[:120]

        status_res = _run_git(['status', '--porcelain'])
        if not status_res or not status_res.stdout.strip():
            messages.info(request, 'Working tree is already clean — nothing to commit.')
            return redirect('tracker:version_control')

        add_res = _run_git(['add', '-A'])
        if not add_res or add_res.returncode != 0:
            messages.error(request, 'Failed to stage changes with git add.')
            return redirect('tracker:version_control')

        commit_res = _run_git(['commit', '-m', commit_message])
        if commit_res and commit_res.returncode == 0:
            messages.success(request, f'Created Git commit: "{commit_message}"')
        else:
            err = commit_res.stderr.strip() if commit_res else 'Unknown Git error'
            messages.error(request, f'Git commit failed: {err}')

    return redirect('tracker:version_control')
