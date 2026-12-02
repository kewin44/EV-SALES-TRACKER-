from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from .models import (
    Manufacturer, EVModel, VehicleSegment,
    SalesRegion, QuarterlySalesRecord, VehicleReview
)
from .roles import assign_role


class UserAuthenticationAndRBACTestCase(TestCase):
    """Test suite for User Authentication (Signup, Login, Logout) and Role-Based Access Control."""

    def setUp(self):
        self.client = Client()

        # Seed reference data
        self.mfg = Manufacturer.objects.create(name='Tata Motors')
        self.ev = EVModel.objects.create(
            manufacturer=self.mfg,
            name='Nexon EV',
            segment='Compact SUV',
            region='North & West',
            units_sold=5120,
            yoy_change='+38%',
            quarter='Q3 2025'
        )

        # Create test users for each role
        self.viewer = User.objects.create_user(username='viewer_user', password='password123')
        assign_role(self.viewer, 'viewer')

        self.editor = User.objects.create_user(username='editor_user', password='password123')
        assign_role(self.editor, 'editor')

        self.admin_user = User.objects.create_user(username='admin_user', password='password123')
        assign_role(self.admin_user, 'admin')

    # =========================================================================
    # 1. Unauthenticated Access Protection
    # =========================================================================
    def test_unauthenticated_access_redirects_to_login(self):
        """Unauthenticated requests to protected pages must redirect to login."""
        response = self.client.get(reverse('tracker:home'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('tracker:login'), response.url)

    # =========================================================================
    # 2. Signup Functionality
    # =========================================================================
    def test_user_signup_with_role(self):
        """Signup creates a new user, hashes password, and assigns selected role."""
        response = self.client.post(reverse('tracker:signup'), {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
            'role': 'editor',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        new_user = User.objects.get(username='newuser')
        self.assertTrue(new_user.groups.filter(name='editor').exists())

    # =========================================================================
    # 3. Login & Logout
    # =========================================================================
    def test_user_login_success(self):
        """Login with valid credentials authenticates the user and creates a session."""
        response = self.client.post(reverse('tracker:login'), {
            'username': 'viewer_user',
            'password': 'password123',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['user'].is_authenticated)

    def test_user_login_invalid_credentials(self):
        """Login with invalid credentials fails and displays error."""
        response = self.client.post(reverse('tracker:login'), {
            'username': 'viewer_user',
            'password': 'wrongpassword',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['user'].is_authenticated)

    def test_user_logout(self):
        """Logout terminates session and redirects to login."""
        self.client.login(username='viewer_user', password='password123')
        response = self.client.post(reverse('tracker:logout'), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['user'].is_authenticated)

    # =========================================================================
    # 4. Role-Based Access Control (RBAC) Permissions
    # =========================================================================
    def test_viewer_role_permissions(self):
        """Viewer can read sales-data but CANNOT access add, edit, or delete."""
        self.client.login(username='viewer_user', password='password123')

        # Allowed: Read list & detail
        res = self.client.get(reverse('tracker:sales_data'))
        self.assertEqual(res.status_code, 200)
        self.assertFalse(res.context['can_edit'])
        self.assertFalse(res.context['can_delete'])

        res_detail = self.client.get(reverse('tracker:model_detail', args=[self.ev.pk]))
        self.assertEqual(res_detail.status_code, 200)

        # Denied: Create
        res_create = self.client.get(reverse('tracker:model_create'), follow=True)
        self.assertTrue(any('Access denied' in str(m) for m in res_create.context['messages']))

        # Denied: Edit
        res_edit = self.client.get(reverse('tracker:model_update', args=[self.ev.pk]), follow=True)
        self.assertTrue(any('Access denied' in str(m) for m in res_edit.context['messages']))

        # Denied: Delete
        res_delete = self.client.get(reverse('tracker:model_delete', args=[self.ev.pk]), follow=True)
        self.assertTrue(any('Access denied' in str(m) for m in res_delete.context['messages']))

    def test_editor_role_permissions(self):
        """Editor can read, create, and edit, but CANNOT delete."""
        self.client.login(username='editor_user', password='password123')

        # Allowed: Read
        res = self.client.get(reverse('tracker:sales_data'))
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.context['can_edit'])
        self.assertFalse(res.context['can_delete'])

        # Allowed: Create
        res_create = self.client.get(reverse('tracker:model_create'))
        self.assertEqual(res_create.status_code, 200)

        # Allowed: Edit
        res_edit = self.client.get(reverse('tracker:model_update', args=[self.ev.pk]))
        self.assertEqual(res_edit.status_code, 200)

        # Denied: Delete
        res_delete = self.client.get(reverse('tracker:model_delete', args=[self.ev.pk]), follow=True)
        self.assertTrue(any('Access denied' in str(m) for m in res_delete.context['messages']))

    def test_admin_role_permissions(self):
        """Admin has full CRUD permissions: read, create, edit, and delete."""
        self.client.login(username='admin_user', password='password123')

        # Allowed: Read
        res = self.client.get(reverse('tracker:sales_data'))
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.context['can_edit'])
        self.assertTrue(res.context['can_delete'])

        # Allowed: Create
        res_create = self.client.get(reverse('tracker:model_create'))
        self.assertEqual(res_create.status_code, 200)

        # Allowed: Edit
        res_edit = self.client.get(reverse('tracker:model_update', args=[self.ev.pk]))
        self.assertEqual(res_edit.status_code, 200)

        # Allowed: Delete
        res_delete = self.client.get(reverse('tracker:model_delete', args=[self.ev.pk]))
        self.assertEqual(res_delete.status_code, 200)


    # =========================================================================
    # 5. File Uploading and Downloading Tests
    # =========================================================================
    def test_document_list_view_authenticated(self):
        """Authenticated users can view the documents page."""
        self.client.login(username='viewer_user', password='password123')
        response = self.client.get(reverse('tracker:document_list'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'tracker/documents.html')

    def test_document_upload_success_editor(self):
        """Editor can upload a valid document (PDF/CSV) with request.FILES."""
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import EVDocument

        self.client.login(username='editor_user', password='password123')
        test_file = SimpleUploadedFile("q3_report.pdf", b"%PDF-1.4 sample pdf content", content_type="application/pdf")

        response = self.client.post(reverse('tracker:document_upload'), {
            'title': 'Test Q3 Sales Report',
            'category': 'report',
            'description': 'Quarterly report test',
            'file': test_file
        }, follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(EVDocument.objects.filter(title='Test Q3 Sales Report').exists())
        doc = EVDocument.objects.get(title='Test Q3 Sales Report')
        self.assertEqual(doc.extension(), 'pdf')
        self.assertEqual(doc.uploaded_by, self.editor)

    def test_document_upload_invalid_extension(self):
        """Uploading unsupported file extensions (e.g. .exe) is rejected."""
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import EVDocument

        self.client.login(username='editor_user', password='password123')
        bad_file = SimpleUploadedFile("malware.exe", b"MZ executable header", content_type="application/x-msdownload")

        response = self.client.post(reverse('tracker:document_upload'), {
            'title': 'Executable File',
            'category': 'other',
            'file': bad_file
        }, follow=True)

        self.assertFalse(EVDocument.objects.filter(title='Executable File').exists())
        self.assertContains(response, 'Unsupported format')

    def test_document_download_increments_count(self):
        """Downloading a document serves it as an attachment and increments download counter."""
        from django.core.files.base import ContentFile
        from .models import EVDocument

        doc = EVDocument.objects.create(
            title='Download Test Spec',
            category='specsheet',
            file_size=25,
            download_count=0
        )
        doc.file.save("spec.txt", ContentFile(b"spec sheet text content"), save=True)

        self.client.login(username='viewer_user', password='password123')
        response = self.client.get(reverse('tracker:document_download', args=[doc.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment', response.headers.get('Content-Disposition', ''))
        doc.refresh_from_db()
        self.assertEqual(doc.download_count, 1)

    def test_document_delete_permission(self):
        """Only admins can delete uploaded documents."""
        from django.core.files.base import ContentFile
        from .models import EVDocument

        doc = EVDocument.objects.create(title='To Delete', category='other', file_size=10)
        doc.file.save("temp.txt", ContentFile(b"temp"), save=True)

        # Viewer cannot delete
        self.client.login(username='viewer_user', password='password123')
        res_viewer = self.client.post(reverse('tracker:document_delete', args=[doc.pk]), follow=True)
        self.assertTrue(EVDocument.objects.filter(pk=doc.pk).exists())

        # Admin can delete
        self.client.login(username='admin_user', password='password123')
        res_admin = self.client.post(reverse('tracker:document_delete', args=[doc.pk]), follow=True)
        self.assertFalse(EVDocument.objects.filter(pk=doc.pk).exists())


class SessionAndCookieTestCase(TestCase):
    """Test suite for Django Session management and Browser Cookie storage."""

    def setUp(self):
        self.client = Client()
        self.mfg = Manufacturer.objects.create(name='Tata Motors')
        self.ev = EVModel.objects.create(
            manufacturer=self.mfg,
            name='Punch EV',
            segment='Compact SUV',
            region='West',
            units_sold=3200,
            yoy_change='+45%',
            quarter='Q3 2025'
        )
        self.user = User.objects.create_user(username='test_session_user', password='password123')
        assign_role(self.user, 'viewer')
        self.client.login(username='test_session_user', password='password123')

    def test_visit_counter_increments_in_session(self):
        """Home page visits increment request.session['visit_count']."""
        # First visit
        res1 = self.client.get(reverse('tracker:home'))
        self.assertEqual(res1.status_code, 200)
        self.assertEqual(self.client.session.get('visit_count'), 1)

        # Second visit
        res2 = self.client.get(reverse('tracker:home'))
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(self.client.session.get('visit_count'), 2)

    def test_last_visit_cookie_set_on_home(self):
        """Home page sets 'last_visit_time' cookie in response headers."""
        response = self.client.get(reverse('tracker:home'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('last_visit_time', response.cookies)
        self.assertTrue(len(response.cookies['last_visit_time'].value) > 0)

    def test_recently_viewed_models_saved_in_session(self):
        """Inspecting an EV model detail view records it into request.session['recently_viewed']."""
        res = self.client.get(reverse('tracker:model_detail', args=[self.ev.pk]))
        self.assertEqual(res.status_code, 200)

        session = self.client.session
        recently_viewed = session.get('recently_viewed', [])
        self.assertEqual(len(recently_viewed), 1)
        self.assertEqual(recently_viewed[0]['id'], self.ev.id)
        self.assertEqual(recently_viewed[0]['name'], 'Punch EV')

    def test_session_info_page_displays_data(self):
        """Session & Cookie inspector dashboard renders active session and cookie data."""
        # Prime session
        self.client.get(reverse('tracker:home'))
        res = self.client.get(reverse('tracker:session_info'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Session &amp; Cookies Inspector')
        self.assertContains(res, 'Active Session Visits')
        self.assertIn('session_items', res.context)
        self.assertIn('cookies_data', res.context)

    def test_session_clear_resets_session(self):
        """Clearing session resets custom keys while maintaining authenticated state."""
        # Populate session
        self.client.get(reverse('tracker:home'))
        self.client.get(reverse('tracker:model_detail', args=[self.ev.pk]))

        # Clear session
        res = self.client.post(reverse('tracker:session_clear'), follow=True)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.client.session.get('visit_count'), 1)
        self.assertEqual(self.client.session.get('recently_viewed', []), [])

    def test_set_and_delete_custom_cookie(self):
        """Setting and deleting custom cookies works via POST forms."""
        # Set custom cookie
        set_res = self.client.post(reverse('tracker:set_custom_cookie'), {
            'cookie_key': 'site_theme',
            'cookie_value': 'dark',
            'cookie_days': '14',
        })
        self.assertEqual(set_res.status_code, 302)
        self.assertIn('site_theme', set_res.cookies)
        self.assertEqual(set_res.cookies['site_theme'].value, 'dark')

        # Delete custom cookie
        del_res = self.client.post(reverse('tracker:delete_custom_cookie'), {
            'cookie_key': 'site_theme',
        })
        self.assertEqual(del_res.status_code, 302)
        # In Django test client, deleted cookies have max-age 0 or empty string
        self.assertIn('site_theme', del_res.cookies)
        self.assertEqual(del_res.cookies['site_theme'].value, '')


class DBMSAndAjaxApiTestCase(TestCase):
    """Test suite for M2M junction table, CHECK constraints, and AJAX Fetch API endpoints."""

    def setUp(self):
        self.client = Client()
        self.mfg = Manufacturer.objects.create(name='BYD', country='China', founded_year=1995)
        self.seg = VehicleSegment.objects.create(name='Mid-size SUV', avg_range_km=520)
        self.region = SalesRegion.objects.create(name='South', hub_city='Bengaluru', charging_stations=1820)
        self.ev = EVModel.objects.create(
            manufacturer=self.mfg,
            segment_category=self.seg,
            name='Atto 3',
            segment='Mid-size SUV',
            region='South',
            units_sold=1110,
            battery_kwh=60.5,
            base_price_lakhs=24.99,
            yoy_change='+22%',
            quarter='Q3 2025'
        )
        self.viewer = User.objects.create_user(username='ajax_viewer', password='password123')
        assign_role(self.viewer, 'viewer')
        self.editor = User.objects.create_user(username='ajax_editor', password='password123')
        assign_role(self.editor, 'editor')

    def test_m2m_junction_quarterly_sales_record(self):
        """EVModel <-> SalesRegion M2M works through QuarterlySalesRecord junction table."""
        rec = QuarterlySalesRecord.objects.create(
            ev_model=self.ev,
            sales_region=self.region,
            quarter='Q3 2025',
            units_sold=550,
            revenue_crores=137.45
        )
        self.assertIn(self.region, self.ev.regions.all())
        self.assertEqual(rec.ev_model, self.ev)

    def test_check_constraint_rejects_invalid_rating(self):
        """Database CHECK constraint blocks rating outside 1..5."""
        from django.db import IntegrityError
        with self.assertRaises(IntegrityError):
            VehicleReview.objects.create(
                ev_model=self.ev,
                author=self.viewer,
                rating=6,
                comment='Invalid rating'
            )

    def test_ajax_sales_search_returns_json(self):
        """GET /api/sales-search/ returns filtered JSON results."""
        self.client.login(username='ajax_viewer', password='password123')
        res = self.client.get(reverse('tracker:api_sales_search'), {'q': 'Atto'})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data['status'], 'ok')
        self.assertEqual(data['count'], 1)
        self.assertEqual(data['results'][0]['name'], 'Atto 3')

    def test_ajax_add_review_creates_review(self):
        """POST /api/sales-data/<pk>/reviews/ validates and saves VehicleReview via JSON."""
        import json
        self.client.login(username='ajax_viewer', password='password123')
        res = self.client.post(
            reverse('tracker:api_add_review', args=[self.ev.pk]),
            data=json.dumps({'rating': 5, 'comment': 'Excellent highway range.'}),
            content_type='application/json'
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data['status'], 'ok')
        self.assertEqual(data['review']['rating'], 5)
        self.assertEqual(VehicleReview.objects.filter(ev_model=self.ev).count(), 1)

    def test_regional_sales_create_editor_only(self):
        """Editors can create QuarterlySalesRecord entries via ModelForm."""
        self.client.login(username='ajax_editor', password='password123')
        res = self.client.post(reverse('tracker:regional_sales_create'), {
            'ev_model': self.ev.pk,
            'sales_region': self.region.pk,
            'quarter': 'Q4 2025',
            'units_sold': 620,
            'revenue_crores': '154.94',
        }, follow=True)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(QuarterlySalesRecord.objects.filter(ev_model=self.ev, quarter='Q4 2025').exists())


class UserProfileImageTestCase(TestCase):
    """Test suite for uploading, replacing, validating, and removing user profile images."""

    def setUp(self):
        import tempfile
        self.temp_media = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_media.cleanup)
        self.override = self.settings(MEDIA_ROOT=self.temp_media.name)
        self.override.enable()
        self.addCleanup(self.override.disable)

        self.client = Client()
        self.user = User.objects.create_user(
            username='profile_tester',
            email='tester@volttrack.example',
            password='password123'
        )
        assign_role(self.user, 'viewer')

    def _make_test_image(self, name='avatar.png', fmt='PNG', size=(200, 200), color=(58, 107, 92)):
        import io
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile

        buf = io.BytesIO()
        img = Image.new('RGB', size, color=color)
        img.save(buf, format=fmt)
        buf.seek(0)
        return SimpleUploadedFile(name, buf.read(), content_type=f'image/{fmt.lower()}')

    def test_profile_requires_login(self):
        res = self.client.get(reverse('tracker:profile'))
        self.assertEqual(res.status_code, 302)
        self.assertIn(reverse('tracker:login'), res.url)

    def test_profile_auto_created_on_user_creation(self):
        from .models import UserProfile
        profile = UserProfile.objects.get(user=self.user)
        self.assertFalse(profile.has_avatar)
        self.assertEqual(profile.get_initials(), 'PR')

    def test_upload_and_replace_profile_image(self):
        import os
        self.client.login(username='profile_tester', password='password123')

        img1 = self._make_test_image(name='first.png', size=(800, 800))
        res = self.client.post(reverse('tracker:profile'), {
            'action': 'upload_avatar',
            'avatar': img1,
        }, follow=True)
        self.assertEqual(res.status_code, 200)

        self.user.profile.refresh_from_db()
        self.assertTrue(self.user.profile.has_avatar)
        first_path = self.user.profile.avatar.path
        self.assertTrue(os.path.isfile(first_path))

        # Verify large image was downscaled to <= 600px
        from PIL import Image
        with Image.open(first_path) as saved_img:
            self.assertLessEqual(saved_img.width, 600)
            self.assertLessEqual(saved_img.height, 600)

        # Replace with a second image and confirm old file is deleted
        img2 = self._make_test_image(name='second.jpg', fmt='JPEG', size=(120, 120))
        res = self.client.post(reverse('tracker:profile'), {
            'action': 'upload_avatar',
            'avatar': img2,
        }, follow=True)
        self.assertEqual(res.status_code, 200)
        self.user.profile.refresh_from_db()
        second_path = self.user.profile.avatar.path
        self.assertTrue(os.path.isfile(second_path))
        self.assertFalse(os.path.exists(first_path))

    def test_reject_invalid_image_file(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        self.client.login(username='profile_tester', password='password123')

        bad_file = SimpleUploadedFile('not_an_image.png', b'plain text content', content_type='image/png')
        res = self.client.post(reverse('tracker:profile'), {
            'action': 'upload_avatar',
            'avatar': bad_file,
        })
        self.assertEqual(res.status_code, 200)
        self.user.profile.refresh_from_db()
        self.assertFalse(self.user.profile.has_avatar)

    def test_remove_profile_image(self):
        import os
        self.client.login(username='profile_tester', password='password123')

        img = self._make_test_image(name='to_delete.png')
        self.client.post(reverse('tracker:profile'), {
            'action': 'upload_avatar',
            'avatar': img,
        })
        self.user.profile.refresh_from_db()
        saved_path = self.user.profile.avatar.path
        self.assertTrue(os.path.isfile(saved_path))

        res = self.client.post(reverse('tracker:profile_remove_avatar'), follow=True)
        self.assertEqual(res.status_code, 200)
        self.user.profile.refresh_from_db()
        self.assertFalse(self.user.profile.has_avatar)
        self.assertFalse(os.path.exists(saved_path))

    def test_update_profile_info(self):
        self.client.login(username='profile_tester', password='password123')
        res = self.client.post(reverse('tracker:profile'), {
            'action': 'update_info',
            'first_name': 'Aarav',
            'last_name': 'Mehta',
            'email': 'aarav@volttrack.example',
            'bio': 'EV market analyst tracking Q3 sales.',
        }, follow=True)
        self.assertEqual(res.status_code, 200)
        self.user.refresh_from_db()
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Aarav')
        self.assertEqual(self.user.profile.get_initials(), 'AM')
        self.assertEqual(self.user.profile.bio, 'EV market analyst tracking Q3 sales.')


class VersionControlTestCase(TestCase):
    """Test suite for the Git Version Control dashboard and RBAC commit endpoint."""

    def setUp(self):
        self.client = Client()
        self.viewer = User.objects.create_user(username='vc_viewer', password='password123')
        assign_role(self.viewer, 'viewer')

        self.editor = User.objects.create_user(username='vc_editor', password='password123')
        assign_role(self.editor, 'editor')

        self.admin_user = User.objects.create_user(username='vc_admin', password='password123')
        assign_role(self.admin_user, 'admin')

    def test_version_control_requires_login(self):
        res = self.client.get(reverse('tracker:version_control'))
        self.assertEqual(res.status_code, 302)
        self.assertIn(reverse('tracker:login'), res.url)

    def test_version_control_forbidden_for_viewer(self):
        self.client.login(username='vc_viewer', password='password123')
        res = self.client.get(reverse('tracker:version_control'))
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, reverse('tracker:sales_data'))

        home_res = self.client.get(reverse('tracker:home'))
        self.assertEqual(home_res.status_code, 200)
        self.assertNotContains(home_res, reverse('tracker:version_control'))

    def test_version_control_page_renders_git_info_for_editor(self):
        self.client.login(username='vc_editor', password='password123')
        res = self.client.get(reverse('tracker:version_control'))
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.context['git_available'])
        self.assertFalse(res.context['can_commit'])
        self.assertContains(res, reverse('tracker:version_control'))

    def test_version_control_commit_forbidden_for_viewer(self):
        self.client.login(username='vc_viewer', password='password123')
        res = self.client.post(reverse('tracker:version_control_commit'), {
            'commit_message': 'Unauthorized commit attempt',
        })
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, reverse('tracker:sales_data'))

    def test_version_control_commit_admin_empty_message_rejected(self):
        self.client.login(username='vc_admin', password='password123')
        res = self.client.post(reverse('tracker:version_control_commit'), {
            'commit_message': '   ',
        }, follow=True)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Please enter a commit message.')


class DashboardTestCase(TestCase):
    """Test suite for the live database-driven VoltTrack Dashboard."""

    def setUp(self):
        self.client = Client()
        self.viewer = User.objects.create_user(username='dash_viewer', password='password123')
        assign_role(self.viewer, 'viewer')

        self.editor = User.objects.create_user(username='dash_editor', password='password123')
        assign_role(self.editor, 'editor')

        self.mfg = Manufacturer.objects.create(name='Tata Motors')
        self.seg = VehicleSegment.objects.create(name='Compact SUV', avg_range_km=420)
        self.region = SalesRegion.objects.create(name='West', hub_city='Mumbai', charging_stations=650)
        self.ev = EVModel.objects.create(
            manufacturer=self.mfg,
            segment_category=self.seg,
            name='Nexon EV',
            segment='Compact SUV',
            region='West',
            units_sold=5000,
            yoy_change='+40%',
            quarter='Q3 2025',
        )
        QuarterlySalesRecord.objects.create(
            ev_model=self.ev,
            sales_region=self.region,
            quarter='Q3 2025',
            units_sold=2500,
            revenue_crores=375.50,
        )
        VehicleReview.objects.create(
            ev_model=self.ev,
            author=self.viewer,
            rating=5,
            comment='Great city range and reliability.',
        )

    def test_home_page_renders_original_overview(self):
        self.client.login(username='dash_viewer', password='password123')
        res = self.client.get(reverse('tracker:home'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Watching India's EV market shift, one quarter at a time")
        self.assertContains(res, reverse('tracker:dashboard'))

    def test_dashboard_renders_live_metrics_and_breakdowns(self):
        self.client.login(username='dash_viewer', password='password123')
        res = self.client.get(reverse('tracker:dashboard'))
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.context['total_units'], 5000)
        self.assertEqual(res.context['total_revenue_crores'], 375.5)
        self.assertEqual(res.context['review_count'], 1)
        self.assertEqual(res.context['avg_rating'], 5.0)
        self.assertEqual(len(res.context['manufacturer_breakdown']), 1)
        self.assertEqual(len(res.context['region_breakdown']), 1)
        self.assertContains(res, 'VoltTrack Dashboard')
        self.assertNotContains(res, '+ Add EV Model')

    def test_dashboard_shows_editor_actions(self):
        self.client.login(username='dash_editor', password='password123')
        res = self.client.get(reverse('tracker:dashboard'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, '+ Add EV Model')





