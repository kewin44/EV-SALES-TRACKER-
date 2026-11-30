import json
import os
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponseBadRequest
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from .models import Student, Document
from .forms import DocumentUploadForm, StudentForm


def hub(request):
    """Hub page presenting all practicals in the guide."""
    student_count = Student.objects.count()
    doc_count = Document.objects.count()
    return render(request, 'djangoapp/hub.html', {
        'student_count': student_count,
        'doc_count': doc_count,
    })


# =====================================================================
# PRACTICAL 4: FETCH API WITH DJANGO BACKEND
# =====================================================================

def student_page(request):
    """
    Renders the student directory page.
    The page fetches student records asynchronously using JavaScript Fetch API.
    """
    return render(request, 'djangoapp/students.html')


def student_data(request):
    """
    API Endpoint: GET /api/students/
    Retrieves student records through the Django ORM and returns JSON.
    """
    course_filter = request.GET.get('course', '').strip()
    query = request.GET.get('q', '').strip()

    students = Student.objects.all().order_by('name')

    if course_filter:
        students = students.filter(course__icontains=course_filter)
    if query:
        students = students.filter(name__icontains=query)

    data = [
        {
            'id': student.id,
            'name': student.name,
            'course': student.course,
            'age': student.age,
            'email': student.email or 'N/A'
        }
        for student in students
    ]
    return JsonResponse({'students': data})


@require_http_methods(["POST"])
def student_create_api(request):
    """
    API Endpoint: POST /api/students/create/
    Optional Extension (Page 15 of guide):
    Asynchronously creates a student record via Fetch API with CSRF protection.
    """
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON format in request body'}, status=400)

    name = data.get('name', '').strip()
    course = data.get('course', '').strip()
    age = data.get('age')
    email = data.get('email', '').strip()

    # Server-side validation
    if not name or not course or age is None:
        return JsonResponse({'error': 'Fields name, course, and age are required.'}, status=400)

    try:
        age = int(age)
        if age < 1 or age > 120:
            return JsonResponse({'error': 'Age must be between 1 and 120.'}, status=400)
    except (ValueError, TypeError):
        return JsonResponse({'error': 'Age must be a valid positive integer.'}, status=400)

    student = Student.objects.create(
        name=name,
        course=course,
        age=age,
        email=email if email else None
    )

    return JsonResponse({
        'success': True,
        'message': f'Student {student.name} added successfully!',
        'student': {
            'id': student.id,
            'name': student.name,
            'course': student.course,
            'age': student.age,
            'email': student.email or 'N/A'
        }
    }, status=201)


# =====================================================================
# PRACTICAL 1: FILE UPLOADS IN DJANGO
# =====================================================================

def document_upload_view(request):
    """
    Practical 1: Handles document uploads with validation (size & extension)
    using request.FILES and lists all documents.
    """
    if request.method == 'POST':
        form = DocumentUploadForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.file_size = request.FILES['file'].size
            doc.save()
            messages.success(request, f'Document "{doc.title}" uploaded successfully!')
            return redirect('document_upload')
        else:
            messages.error(request, 'Upload failed. Please check form errors below.')
    else:
        form = DocumentUploadForm()

    documents = Document.objects.all().order_by('-uploaded_at')
    return render(request, 'djangoapp/upload.html', {
        'form': form,
        'documents': documents,
    })


def document_delete_view(request, pk):
    """Delete an uploaded document and its physical file."""
    doc = get_object_or_404(Document, pk=pk)
    if request.method == 'POST':
        title = doc.title
        # Delete file from storage
        if doc.file and os.path.isfile(doc.file.path):
            try:
                os.remove(doc.file.path)
            except OSError:
                pass
        doc.delete()
        messages.success(request, f'Document "{title}" deleted successfully.')
    return redirect('document_upload')

