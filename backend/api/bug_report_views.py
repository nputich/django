import logging

from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

from .contact_email import send_bug_report_notification
from .models import ContactSubmission
from .serializers import BugReportSerializer

logger = logging.getLogger(__name__)

BUG_REPORT_SUBJECT_PREFIX = "[Bug] "


class OptionalJWTAuthentication(JWTAuthentication):
    """Identify signed-in reporters, but treat bad or expired tokens as anonymous.

    The frontend logs users out on any 401, so a stale token must never fail a bug report.
    """

    def authenticate(self, request):
        try:
            return super().authenticate(request)
        except (AuthenticationFailed, InvalidToken, TokenError):
            return None


class BugReportThrottle(SimpleRateThrottle):
    scope = "bug_report"
    rate = "10/hour"

    def get_cache_key(self, request, view):
        if request.user and request.user.is_authenticated:
            ident = f"user-{request.user.pk}"
        else:
            ident = self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class BugReportView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = [OptionalJWTAuthentication]
    throttle_classes = [BugReportThrottle]

    def post(self, request):
        serializer = BugReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        thanks = {"detail": "Thanks — your bug report was sent."}

        if data.get("website"):
            return Response(thanks, status=status.HTTP_201_CREATED)

        description = data["description"].strip()
        if not description:
            return Response(
                {"description": ["Please describe the problem."]},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = request.user if request.user.is_authenticated else None
        reply_email = (data.get("email") or "").strip() or (user.email if user else "")
        if user:
            reporter = f"{user.username} (user id {user.pk}, account email {user.email or 'none'})"
        else:
            reporter = "Not signed in"
        page_url = (data.get("page_url") or "").strip()

        ContactSubmission.objects.create(
            name=user.username if user else "Anonymous",
            email=reply_email,
            subject=(BUG_REPORT_SUBJECT_PREFIX + (page_url or "bug report"))[:200],
            message=description,
        )
        try:
            send_bug_report_notification(
                description=description,
                reporter=reporter,
                reply_email=reply_email,
                page_url=page_url,
                user_agent=(data.get("user_agent") or "").strip(),
                screen=(data.get("screen") or "").strip(),
                recent_errors=[e.strip() for e in data.get("recent_errors") or [] if e.strip()],
            )
        except Exception:
            logger.exception("Bug report email send failed")
            return Response(
                {
                    "detail": (
                        "Your report was saved but the email could not be sent. "
                        "Please try again later."
                    )
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response(thanks, status=status.HTTP_201_CREATED)
