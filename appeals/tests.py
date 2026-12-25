import io
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from .models import Appeal
from .services.google_sheets import append_to_google_sheet


def demo_data(**overrides):
    data = {
        "full_name": "Тестовый Пользователь",
        "phone": "+70000000000",
        "email": "demo@example.invalid",
        "address": "Тестовая улица, 1",
        "message": "Демонстрационное обращение",
        "consent": "on",
    }
    data.update(overrides)
    return data


class AppealTests(TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.settings_override = self.settings(
            MEDIA_ROOT=self.root / "media",
            DEMO_SHEET_PATH=self.root / "appeals.jsonl",
        )
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)

    def test_homepage(self):
        response = self.client.get(reverse("pages:index"))
        self.assertContains(response, "Портал")
        self.assertContains(response, "Тестовый")

    def test_legal_demo_pages(self):
        for name in ("pages:privacy", "pages:consent_full"):
            self.assertContains(self.client.get(reverse(name)), "Условия демоверсии")

    def test_submission_via_both_routes(self):
        for route in ("pages:index", "appeals:submit"):
            response = self.client.post(reverse(route), demo_data())
            self.assertRedirects(response, "/#appeal", fetch_redirect_response=False)
        self.assertEqual(Appeal.objects.count(), 2)
        self.assertEqual(len(mail.outbox), 2)
        appeal = Appeal.objects.first()
        self.assertTrue(appeal.email_sent)
        self.assertEqual(appeal.sheet_row_id, f"demo-{appeal.pk}")
        self.assertEqual(len(self.root.joinpath("appeals.jsonl").read_text().splitlines()), 2)
        self.assertIsNone(appeal.consent_ip)

    def test_invalid_phone_and_consent(self):
        response = self.client.post(reverse("pages:index"), demo_data(phone="12", consent=""))
        self.assertContains(response, "11 цифр")
        self.assertFalse(Appeal.objects.exists())

    def test_real_csrf_required(self):
        from django.test import Client
        response = Client(enforce_csrf_checks=True).post(reverse("pages:index"), demo_data())
        self.assertEqual(response.status_code, 403)

    def test_reject_non_image_content(self):
        file = SimpleUploadedFile("fake.png", b"not an image", content_type="image/png")
        response = self.client.post(reverse("pages:index"), demo_data(files=[file]))
        self.assertContains(response, "Не удалось прочитать изображение")
        self.assertFalse(Appeal.objects.exists())

    def test_multiple_images_are_saved_with_generated_names(self):
        buffer = io.BytesIO()
        Image.new("RGB", (8, 8), color="blue").save(buffer, format="PNG")
        files = [
            SimpleUploadedFile(f"test-{i}.png", buffer.getvalue(), content_type="image/png")
            for i in range(2)
        ]
        response = self.client.post(reverse("appeals:submit"), demo_data(files=files))
        self.assertEqual(response.status_code, 302)
        paths = json.loads(Appeal.objects.get().files)
        self.assertEqual(len(paths), 2)
        self.assertNotEqual(paths[0], paths[1])
        for path in paths:
            self.assertTrue((self.root / "media" / path).is_file())
            self.assertTrue(path.startswith("appeals/"))
            self.assertTrue(path.endswith(".png"))

    def test_sheet_failure_does_not_lose_appeal(self):
        with patch("appeals.services.submission.append_appeal_to_sheet", side_effect=OSError):
            with self.assertLogs("appeals.services.submission", level="ERROR"):
                response = self.client.post(reverse("pages:index"), demo_data())
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Appeal.objects.get().sheet_row_id, "")

    def test_live_integration_is_blocked(self):
        with self.assertRaises(RuntimeError):
            append_to_google_sheet(None, spreadsheet_id="demo", credentials_path="unused.json")

    def test_admin_requires_login(self):
        response = self.client.get(reverse("admin:appeals_appeal_changelist"))
        self.assertEqual(response.status_code, 302)
        admin = get_user_model().objects.create_superuser("demo-admin", password="test-password-only")
        self.client.force_login(admin)
        self.assertEqual(self.client.get(reverse("admin:appeals_appeal_changelist")).status_code, 200)
