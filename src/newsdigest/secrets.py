from __future__ import annotations

from newsdigest.config import RuntimeSettings
from newsdigest.models import AppConfig

PROHIBITED_SECRET_HINTS = ("HARVARD", "HOLLIS", "LIBRARY", "SSO", "SHIBBOLETH", "COOKIE", "BROWSER")


def validate_runtime_secrets(config: AppConfig, settings: RuntimeSettings, send: bool) -> list[str]:
    issues: list[str] = []

    if any(hint in (settings.smtp_username or "").upper() for hint in PROHIBITED_SECRET_HINTS):
        issues.append("Do not use Harvard or institutional credentials in GitHub Secrets.")

    if config.summarization.provider == "openai" and not settings.openai_api_key:
        issues.append("OPENAI_API_KEY is required when summarization.provider is openai.")

    if not send:
        return issues

    provider = config.email.provider
    if provider == "console":
        return issues

    if not settings.email_to:
        issues.append("NEWSDIGEST_EMAIL_TO is required to send email.")
    if not settings.email_from:
        issues.append("NEWSDIGEST_EMAIL_FROM is required to send email.")
    if provider == "smtp":
        for name, value in {
            "NEWSDIGEST_SMTP_HOST": settings.smtp_host,
            "NEWSDIGEST_SMTP_USERNAME": settings.smtp_username,
            "NEWSDIGEST_SMTP_PASSWORD": settings.smtp_password,
        }.items():
            if not value:
                issues.append(f"{name} is required for SMTP delivery.")
    if provider == "resend" and not settings.resend_api_key:
        issues.append("NEWSDIGEST_RESEND_API_KEY is required for Resend delivery.")
    if provider == "sendgrid" and not settings.sendgrid_api_key:
        issues.append("NEWSDIGEST_SENDGRID_API_KEY is required for SendGrid delivery.")

    return issues

