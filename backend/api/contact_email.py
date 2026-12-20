from django.conf import settings
from django.core.mail import EmailMessage


def send_contact_notification(*, name: str, email: str, subject: str, message: str) -> None:
    inbox = settings.CONTACT_INBOX_EMAIL
    email_subject = f"[communiB Contact] {subject}"
    body = (
        f"Name: {name}\n"
        f"Email: {email}\n"
        f"Subject: {subject}\n\n"
        f"{message}"
    )
    msg = EmailMessage(
        subject=email_subject,
        body=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[inbox],
        reply_to=[email],
    )
    msg.send(fail_silently=False)


def send_bug_report_notification(
    *,
    description: str,
    reporter: str,
    reply_email: str,
    page_url: str,
    user_agent: str,
    screen: str,
    recent_errors: list[str],
) -> None:
    inbox = settings.CONTACT_INBOX_EMAIL
    first_line = description.splitlines()[0] if description else ""
    summary = first_line[:80] + ("…" if len(first_line) > 80 else "")
    errors = "\n".join(f"  - {e}" for e in recent_errors) or "  (none captured)"
    body = (
        f"Reporter: {reporter}\n"
        f"Reply email: {reply_email or '(not provided)'}\n"
        f"Page: {page_url or '(unknown)'}\n"
        f"Browser: {user_agent or '(unknown)'}\n"
        f"Screen: {screen or '(unknown)'}\n"
        f"Recent page errors:\n{errors}\n\n"
        f"Description:\n{description}"
    )
    msg = EmailMessage(
        subject=f"[communiB Bug Report] {summary}",
        body=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[inbox],
        reply_to=[reply_email] if reply_email else None,
    )
    msg.send(fail_silently=False)
