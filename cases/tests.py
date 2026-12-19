from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.core.management.base import CommandError
from django.contrib.staticfiles import finders
import re, json
from cases.history import record_event
from django.test import Client
from .models import Case
from cases.models import Case
from .models import AnatomyModel, CaseEvent, Marker

User = get_user_model()
@override_settings(DEBUG=True)
class SeedDemoTests(TestCase):
    def test_creates_two_users_and_five_cases(self):
        call_command("seed_demo")
        self.assertEqual(get_user_model().objects.count(), 2)
        self.assertEqual(Case.objects.count(), 5)

    def test_running_twice_makes_no_duplicates(self):
        call_command("seed_demo")
        call_command("seed_demo")
        self.assertEqual(Case.objects.count(), 5)

    def test_each_user_owns_their_cases(self):
        call_command("seed_demo")
        self.assertEqual(Case.objects.filter(owner__username="alice").count(), 3)
        self.assertEqual(Case.objects.filter(owner__username="bob").count(), 2)

    def test_password_is_hashed(self):
        call_command("seed_demo")
        alice = get_user_model().objects.get(username="alice")
        self.assertNotEqual(alice.password, "demo-pass-123")
        self.assertTrue(alice.check_password("demo-pass-123"))

class SeedDemoGuardTests(TestCase):
    def test_refuses_to_run_when_debug_off(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo")

class CaseListTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.alice = User.objects.create_user(username="alice", password="demo-pass-123")
        self.bob = User.objects.create_user(username="bob", password="demo-pass-123")
        Case.objects.create(owner=self.alice, patient_name="Ann Lee", mrn="MRN-1001", age=34)
        Case.objects.create(owner=self.bob, patient_name="Ben Cho", mrn="MRN-2001", age=51)

    def test_case_list_needs_login(self):
        response = self.client.get(reverse("case_list"))
        self.assertRedirects(response, "/accounts/login/?next=/")

    def test_user_sees_only_own_cases(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("case_list"))
        self.assertContains(response, "MRN-1001")
        self.assertNotContains(response, "MRN-2001")

class CaseDetailTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.alice = User.objects.create_user(username="alice", password="demo-pass-123")
        self.bob = User.objects.create_user(username="bob", password="demo-pass-123")
        self.alice_case = Case.objects.create(owner=self.alice, patient_name="Ann Lee", mrn="MRN-1001", age=34)
        self.bob_case = Case.objects.create(owner=self.bob, patient_name="Ben Cho", mrn="MRN-2001", age=51)

    def test_case_detail_needs_login(self):
        url = reverse("case_detail", args=[self.alice_case.pk])
        response = self.client.get(url)
        self.assertRedirects(response, f"/accounts/login/?next={url}")

    def test_owner_can_open_case(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("case_detail", args=[self.alice_case.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "MRN-1001")

    def test_user_cannot_open_another_users_case(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("case_detail", args=[self.bob_case.pk]))
        self.assertEqual(response.status_code, 404)

class CaseDetailLoggedOutTests(TestCase):
    def test_missing_case_redirects_to_login(self):
        url = reverse("case_detail", args=[9999])
        response = self.client.get(url)
        self.assertRedirects(response, f"{reverse('login')}?next={url}")       


class CaseViewerTests(TestCase):
    def test_case_page_has_viewer_and_reset_button(self):
        user = get_user_model().objects.create_user(username="dana", password="pass-12345")
        case = Case.objects.create(owner=user, patient_name="Test Kid", mrn="MRN-9001", age=10)
        self.client.login(username="dana", password="pass-12345")
        response = self.client.get(reverse("case_detail", args=[case.pk]))
        self.assertContains(response, 'id="viewer"')
        self.assertContains(response, "/static/models/knee/")
        self.assertContains(response, 'id="reset-view"')

    def test_case_page_has_review_tools(self):
        user = get_user_model().objects.create_user(username="erin", password="pass-12345")
        case = Case.objects.create(owner=user, patient_name="Test Teen", mrn="MRN-9002", age=15)
        self.client.login(username="erin", password="pass-12345")
        response = self.client.get(reverse("case_detail", args=[case.pk]))
        self.assertContains(response, 'id="parts"')
        self.assertContains(response, 'id="opacity"')
        self.assertContains(response, 'id="marker-mode"')
        self.assertContains(response, 'id="clear-markers"')

class ViewerAssetTests(TestCase):
    @override_settings(DEBUG=True)
    def test_every_part_file_in_viewer_js_exists(self):
        with open(finders.find("js/viewer.js")) as f:
            text = f.read()
        self.assertIn("dataset.parts", text)
        call_command("seed_demo")
        for model in AnatomyModel.objects.all():
            for part in model.part_names():
                path = f"models/{model.folder}/{part.lower()}.obj"
                self.assertTrue(finders.find(path), path)

    def test_vendored_three_files_exist(self):
        for path in [
            "vendor/three.module.min.js",
            "vendor/addons/controls/OrbitControls.js",
            "vendor/addons/loaders/OBJLoader.js",
        ]:
            self.assertTrue(finders.find(path), path)


class CaseDetailEscapingTests(TestCase):
    def test_patient_name_is_escaped(self):
        user = get_user_model().objects.create_user(username="fay", password="pass-12345")
        case = Case.objects.create(
            owner=user, patient_name="<b>Bold</b>", mrn="MRN-9003", age=9
        )
        self.client.login(username="fay", password="pass-12345")
        response = self.client.get(reverse("case_detail", args=[case.pk]))
        self.assertNotContains(response, "<b>Bold</b>")
        self.assertContains(response, "&lt;b&gt;Bold&lt;/b&gt;")

class CaseHistoryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="gail", password="pass-12345", first_name="Gail"
        )
        self.case = Case.objects.create(
            owner=self.user, patient_name="History Patient", mrn="MRN-9004", age=10
        )

    def test_record_event_saves_old_and_new(self):
        event = record_event(self.case, self.user, "status", "new", "in_review")
        self.assertEqual(event.old_value, "new")
        self.assertEqual(event.new_value, "in_review")
        self.assertEqual(self.case.events.count(), 1)

    def test_record_event_skips_unchanged_value(self):
        self.assertIsNone(record_event(self.case, self.user, "status", "new", "new"))
        self.assertEqual(self.case.events.count(), 0)

    def test_case_page_shows_history(self):
        record_event(self.case, self.user, "status", "new", "in_review")
        self.client.login(username="gail", password="pass-12345")
        response = self.client.get(reverse("case_detail", args=[self.case.pk]))
        self.assertContains(response, "Change history")
        self.assertContains(response, "Gail changed status")

    def test_case_page_without_history(self):
        self.client.login(username="gail", password="pass-12345")
        response = self.client.get(reverse("case_detail", args=[self.case.pk]))
        self.assertContains(response, "No changes yet.")

class CaseUpdateTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="hank", password="pass-12345")
        User.objects.create_user(username="ivy", password="pass-12345")
        self.case = Case.objects.create(
            owner=self.owner, patient_name="Test Kid", mrn="MRN-9005", age=9
        )
        self.url = reverse("case_detail", args=[self.case.pk])

    def test_owner_can_save_note_and_status(self):
        self.client.login(username="hank", password="pass-12345")
        response = self.client.post(self.url, {"status": "in_review", "note": "Check the kneecap."})
        self.assertRedirects(response, self.url)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, "in_review")
        self.assertEqual(self.case.note, "Check the kneecap.")
        self.assertEqual(CaseEvent.objects.filter(case=self.case).count(), 2)

    def test_saving_without_changes_records_nothing(self):
        self.client.login(username="hank", password="pass-12345")
        self.client.post(self.url, {"status": self.case.status, "note": self.case.note})
        self.assertFalse(CaseEvent.objects.filter(case=self.case).exists())

    def test_other_user_cannot_update_case(self):
        self.client.login(username="ivy", password="pass-12345")
        response = self.client.post(self.url, {"status": "done", "note": "Not mine."})
        self.assertEqual(response.status_code, 404)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, "new")
        self.assertFalse(CaseEvent.objects.filter(case=self.case).exists())

    def test_invalid_status_is_rejected(self):
        self.client.login(username="hank", password="pass-12345")
        response = self.client.post(self.url, {"status": "bogus", "note": ""})
        self.assertEqual(response.status_code, 200)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, "new")

class MarkerApiTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="jack", password="pass-12345")
        User.objects.create_user(username="kim", password="pass-12345")
        self.case = Case.objects.create(
            owner=self.owner, patient_name="Test Kid", mrn="MRN-9006", age=11
        )
        self.url = reverse("case_markers", args=[self.case.pk])

    def post_marker(self, data):
        return self.client.post(self.url, json.dumps(data), content_type="application/json")

    def test_owner_can_add_list_and_clear_markers(self):
        self.client.login(username="jack", password="pass-12345")
        response = self.post_marker({"x": 1.5, "y": -2, "z": 0.25, "part": "Femur"})
        self.assertEqual(response.status_code, 201)
        response = self.client.get(self.url)
        self.assertEqual(len(response.json()["markers"]), 1)
        self.assertEqual(response.json()["markers"][0]["part"], "Femur")
        response = self.client.delete(self.url)
        self.assertEqual(response.json()["deleted"], 1)
        self.assertFalse(Marker.objects.filter(case=self.case).exists())

    def test_marker_changes_are_in_history(self):
        self.client.login(username="jack", password="pass-12345")
        self.post_marker({"x": 1, "y": 2, "z": 3, "part": "Tibia"})
        self.client.delete(self.url)
        fields = list(CaseEvent.objects.filter(case=self.case).values_list("field", flat=True))
        self.assertEqual(fields, ["markers", "markers"])

    def test_other_user_cannot_read_add_or_clear_markers(self):
        Marker.objects.create(case=self.case, created_by=self.owner, x=0, y=0, z=0)
        self.client.login(username="kim", password="pass-12345")
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.post_marker({"x": 1, "y": 1, "z": 1}).status_code, 404)
        self.assertEqual(self.client.delete(self.url).status_code, 404)
        self.assertEqual(Marker.objects.filter(case=self.case).count(), 1)

    def test_bad_marker_data_is_rejected(self):
        self.client.login(username="jack", password="pass-12345")
        self.assertEqual(self.post_marker({"x": "abc", "y": 1, "z": 1}).status_code, 400)
        self.assertEqual(self.post_marker({"x": 1, "y": 1}).status_code, 400)
        self.assertEqual(self.post_marker([1, 2, 3]).status_code, 400)
        self.assertFalse(Marker.objects.filter(case=self.case).exists())

    def test_logged_out_user_is_sent_to_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)

class MarkerReviewFixTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("lee", password="pass-12345")
        self.case = Case.objects.create(owner=self.user, patient_name="Test Patient", mrn="MRN-9007", age=10)
        self.url = reverse("case_markers", args=[self.case.pk])
        self.client.force_login(self.user)

    def post(self, body):
        return self.client.post(self.url, body, content_type="application/json")

    def test_101st_marker_is_rejected(self):
        Marker.objects.bulk_create([
            Marker(case=self.case, created_by=self.user, x=0, y=0, z=0) for _ in range(100)
        ])
        response = self.post({"x": 1, "y": 1, "z": 1})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.case.markers.count(), 100)

    def test_huge_number_is_rejected(self):
        response = self.post('{"x": 1' + "0" * 400 + ', "y": 1, "z": 1}')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.case.markers.count(), 0)

    def test_clear_on_empty_case_records_nothing(self):
        response = self.client.delete(self.url)
        self.assertEqual(response.json()["deleted"], 0)
        self.assertEqual(self.case.events.count(), 0)

class QaFixTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("max", password="pass-12345")
        self.case = Case.objects.create(owner=self.user, patient_name="Test Patient", mrn="MRN-9008", age=12)
        self.url = reverse("case_markers", args=[self.case.pk])
        self.detail = reverse("case_detail", args=[self.case.pk])
        self.client.force_login(self.user)

    def post_marker(self, part):
        return self.client.post(
            self.url,
            data=json.dumps({"x": 1, "y": 2, "z": 3, "part": part}),
            content_type="application/json",
        )

    def test_unknown_part_rejected(self):
        self.assertEqual(self.post_marker("Skull").status_code, 400)
        self.assertEqual(self.case.markers.count(), 0)

    def test_known_part_saved(self):
        self.assertEqual(self.post_marker("Femur").status_code, 201)

    def test_marker_rows_hidden_from_history(self):
        self.post_marker("Femur")
        response = self.client.get(self.detail)
        self.assertNotContains(response, "added on Femur")

    def test_long_note_rejected(self):
        self.client.post(self.detail, {"status": "in_review", "note": "x" * 2001})
        self.case.refresh_from_db()
        self.assertEqual(self.case.note, "")

    def test_logged_out_marker_post_redirects(self):
        self.client.logout()
        self.assertEqual(self.post_marker("Femur").status_code, 302)

    def test_csrf_enforced_on_markers(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.delete(self.url).status_code, 403)

class ReviewPolishTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("pat", password="pass-12345")
        self.case = Case.objects.create(owner=self.user, patient_name="Test Patient", mrn="MRN-9001", age=40)
        self.client.login(username="pat", password="pass-12345")

    def save(self):
        return self.client.post(
            reverse("case_detail", args=[self.case.pk]),
            {"status": "in_review", "note": "Looks fine"},
            follow=True,
        )

    def test_save_shows_saved_message(self):
        self.assertContains(self.save(), "Saved.")

    def test_history_shows_status_label(self):
        label = dict(Case._meta.get_field("status").choices)["in_review"]
        response = self.save()
        self.assertContains(response, f'to "{label}"')
        self.assertNotContains(response, 'to "in_review"')

class AnatomyModelTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="fran", password="pass-12345")
        self.client.login(username="fran", password="pass-12345")

    def test_case_without_model_uses_knee(self):
        case = Case.objects.create(owner=self.user, patient_name="No Model", mrn="MRN-9101", age=9)
        response = self.client.get(reverse("case_detail", args=[case.pk]))
        self.assertContains(response, "/static/models/knee/")

    def test_case_loads_its_own_model_folder(self):
        hip = AnatomyModel.objects.create(name="Hip", folder="hip")
        case = Case.objects.create(
            owner=self.user, patient_name="Hip Case", mrn="MRN-9102", age=11, anatomy_model=hip
        )
        response = self.client.get(reverse("case_detail", args=[case.pk]))
        self.assertContains(response, "/static/models/hip/")
        self.assertNotContains(response, "/static/models/knee/")

class AnatomyPartsTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="gus", password="pass-12345")
        self.client.login(username="gus", password="pass-12345")
        ankle = AnatomyModel.objects.create(name="Ankle", folder="ankle", parts="Tibia,Fibula,Talus,Calcaneus")
        self.knee_case = Case.objects.create(owner=self.user, patient_name="Knee", mrn="MRN-9201", age=10)
        self.ankle_case = Case.objects.create(
            owner=self.user, patient_name="Ankle", mrn="MRN-9202", age=12, anatomy_model=ankle
        )

    def add_marker(self, case, part):
        return self.client.post(
            reverse("case_markers", args=[case.pk]),
            data=json.dumps({"x": 0, "y": 0, "z": 0, "part": part}),
            content_type="application/json",
        )

    def test_page_lists_the_models_parts(self):
        response = self.client.get(reverse("case_detail", args=[self.ankle_case.pk]))
        self.assertContains(response, 'data-parts="Tibia,Fibula,Talus,Calcaneus"')

    def test_marker_part_must_belong_to_the_cases_model(self):
        self.assertEqual(self.add_marker(self.ankle_case, "Talus").status_code, 201)
        self.assertEqual(self.add_marker(self.knee_case, "Talus").status_code, 400)
        self.assertEqual(self.add_marker(self.knee_case, "Patella").status_code, 201)