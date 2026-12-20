from unittest import mock

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from api.models import ContactSubmission

URL = "/api/bug-report/"


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    CONTACT_INBOX_EMAIL="inbox@example.com",
)
class BugReportTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_anonymous_report_emails_contact_inbox(self):
        res = self.client.post(
            URL,
            {
                "description": "The Save button does nothing\nSteps: click save",
                "email": "reporter@example.com",
                "page_url": "https://communibetter.com/dashboard",
                "user_agent": "TestBrowser/1.0",
                "screen": "390x844",
                "recent_errors": ["TypeError: x is undefined"],
            },
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(len(mail.outbox), 1)
        msg = mail.outbox[0]
        self.assertEqual(msg.to, ["inbox@example.com"])
        self.assertEqual(msg.reply_to, ["reporter@example.com"])
        self.assertIn("The Save button does nothing", msg.subject)
        self.assertNotIn("Steps", msg.subject)
        self.assertIn("Not signed in", msg.body)
        self.assertIn("https://communibetter.com/dashboard", msg.body)
        self.assertIn("TypeError: x is undefined", msg.body)
        saved = ContactSubmission.objects.get()
        self.assertTrue(saved.subject.startswith("[Bug] "))
        self.assertEqual(saved.name, "Anonymous")

    def test_signed_in_report_includes_account(self):
        user = User.objects.create_user("alice", "alice@example.com", "pw")
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")
        res = self.client.post(URL, {"description": "Broken chart"}, format="json")
        self.assertEqual(res.status_code, 201)
        msg = mail.outbox[0]
        self.assertIn("alice (user id", msg.body)
        self.assertEqual(msg.reply_to, ["alice@example.com"])

    def test_invalid_token_is_treated_as_anonymous(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not-a-real-token")
        res = self.client.post(URL, {"description": "Something broke"}, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertIn("Not signed in", mail.outbox[0].body)
        self.assertIsNone(mail.outbox[0].reply_to or None)

    def test_description_required(self):
        res = self.client.post(URL, {"description": "   "}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(len(mail.outbox), 0)

    def test_honeypot_silently_drops(self):
        res = self.client.post(
            URL, {"description": "spam", "website": "http://spam.example"}, format="json"
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(len(mail.outbox), 0)
        self.assertFalse(ContactSubmission.objects.exists())

    def test_throttled_after_ten_reports(self):
        for _ in range(10):
            self.assertEqual(
                self.client.post(URL, {"description": "bug"}, format="json").status_code, 201
            )
        res = self.client.post(URL, {"description": "bug"}, format="json")
        self.assertEqual(res.status_code, 429)

    def test_email_failure_returns_503_but_saves(self):
        with mock.patch(
            "api.bug_report_views.send_bug_report_notification", side_effect=RuntimeError
        ):
            res = self.client.post(URL, {"description": "bug"}, format="json")
        self.assertEqual(res.status_code, 503)
        self.assertTrue(ContactSubmission.objects.exists())
