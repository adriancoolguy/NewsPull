from __future__ import annotations

import email
import imaplib
import re
from datetime import datetime, timedelta, timezone
from email.header import decode_header, make_header
from email.message import Message
from html import unescape

from bs4 import BeautifulSoup

from newsdigest.canonicalize import canonicalize_url, domain_from_url, stable_id
from newsdigest.connectors.base import BaseConnector, FetchContext
from newsdigest.models import Article

URL_RE = re.compile(r"https?://[^\s<>\"]+")


def _message_text(message: Message) -> str:
    parts: list[str] = []
    if message.is_multipart():
        for part in message.walk():
            content_type = part.get_content_type()
            if content_type not in {"text/plain", "text/html"}:
                continue
            payload = part.get_payload(decode=True)
            if not payload:
                continue
            text = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
            if content_type == "text/html":
                text = BeautifulSoup(text, "html.parser").get_text(" ")
            parts.append(text)
    else:
        payload = message.get_payload(decode=True)
        if payload:
            parts.append(payload.decode(message.get_content_charset() or "utf-8", errors="replace"))
    return unescape("\n".join(parts))


class NewsletterEmailConnector(BaseConnector):
    async def fetch(self, context: FetchContext) -> list[Article]:
        runtime = context.runtime
        if not (runtime.imap_host and runtime.imap_username and runtime.imap_password):
            return []

        since = (datetime.now(timezone.utc) - timedelta(hours=context.app_config.digest.lookback_hours)).strftime(
            "%d-%b-%Y"
        )
        articles: list[Article] = []

        with imaplib.IMAP4_SSL(runtime.imap_host) as mailbox:
            mailbox.login(runtime.imap_username, runtime.imap_password)
            mailbox.select(runtime.imap_mailbox)
            _, data = mailbox.search(None, f'(SINCE "{since}")')
            ids = data[0].split()[-self.source.max_items :]
            for message_id in ids:
                _, fetched = mailbox.fetch(message_id, "(RFC822)")
                if not fetched or not isinstance(fetched[0], tuple):
                    continue
                message = email.message_from_bytes(fetched[0][1])
                subject = str(make_header(decode_header(message.get("Subject", ""))))
                body = _message_text(message)
                for match in URL_RE.findall(body)[:4]:
                    canonical = canonicalize_url(match.rstrip(").,]"))
                    articles.append(
                        Article(
                            id=stable_id(self.source.name, subject, canonical),
                            source_name=self.source.name,
                            source_kind=self.source.kind,
                            source_url="imap",
                            title=subject or domain_from_url(canonical),
                            url=match,
                            canonical_url=canonical,
                            snippet=body[:500],
                            category=self.source.category,
                            tags=self.source.tags,
                            premium=self.source.premium,
                            limited_access=self.source.limited_access_default,
                            source_weight=self.source.weight,
                            metadata={"newsletter_subject": subject},
                        )
                    )
        return articles
