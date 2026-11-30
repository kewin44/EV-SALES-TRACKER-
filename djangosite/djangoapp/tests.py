import json
from django.test import TestCase, Client
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from .models import Student, Document


class AsyncWebPracticalsTestCase(TestCase):
    """Test suite for Django Asynchronous Web Requests & File Handling practicals."""

    def setUp(self):
        self.client = Client()
        self.student1 = Student.objects.create(name='Aarav', course='MSc Data Science', age=22)
        self.student2 = Student.objects.create(name='Diya', course='MSc Statistics', age=23)

    # =========================================================================
    # Practical 4: Fetch API with Django Backend
    # =========================================================================

    def test_student_page_renders_html(self):
        """Test that /students/ renders the students.html template."""
        response = self.client.get(reverse('student_page'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'djangoapp/students.html')
        self.assertContains(response, 'Student Directory')

    def test_student_data_api_get(self):
        """Test GET /api/students/ returns JSON format with students list."""
        response = self.client.get(reverse('student_data'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')

        data = response.json()
        self.assertIn('students', data)
        self.assertEqual(len(data['students']), 2)
        self.assertEqual(data['students'][0]['name'], 'Aarav')

    def test_student_create_api_post(self):
        """Test POST /api/students/create/ creates a student via JSON."""
        payload = {
            'name': 'Meera',
            'course': 'MSc Data Science',
            'age': 22,
            'email': 'meera@example.com'
        }
        response = self.client.post(
            reverse('student_create_api'),
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertTrue(Student.objects.filter(name='Meera').exists())

    # =========================================================================
    # Practical 1: File Uploads in Django
    # =========================================================================

    def test_document_upload_success(self):
        """Test valid document upload with request.FILES and metadata saving."""
        test_file = SimpleUploadedFile("assignment.pdf", b"PDF file content test bytes", content_type="application/pdf")
        response = self.client.post(reverse('document_upload'), {
            'title': 'Machine Learning Assignment',
            'file': test_file
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Document.objects.filter(title='Machine Learning Assignment').exists())
        doc = Document.objects.get(title='Machine Learning Assignment')
        self.assertEqual(doc.extension(), '.pdf')

    def test_document_upload_invalid_extension(self):
        """Test that unsupported extensions are rejected by form validation."""
        test_file = SimpleUploadedFile("malicious.exe", b"executable bytes", content_type="application/x-msdownload")
        response = self.client.post(reverse('document_upload'), {
            'title': 'Suspicious File',
            'file': test_file
        }, follow=True)
        self.assertFalse(Document.objects.filter(title='Suspicious File').exists())
        self.assertContains(response, 'Unsupported file format')

    def test_document_delete(self):
        """Test document deletion."""
        test_file = SimpleUploadedFile("to_delete.txt", b"plain text", content_type="text/plain")
        doc = Document.objects.create(title='Temporary Document', file=test_file, file_size=10)
        response = self.client.post(reverse('document_delete', args=[doc.pk]), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Document.objects.filter(pk=doc.pk).exists())

