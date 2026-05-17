from newsdigest.connectors.api import ApiConnector
from newsdigest.connectors.base import BaseConnector, FetchContext
from newsdigest.connectors.google_news import GoogleNewsConnector
from newsdigest.connectors.manual_urls import ManualUrlConnector
from newsdigest.connectors.newsletter_email import NewsletterEmailConnector
from newsdigest.connectors.rss import RSSConnector
from newsdigest.models import SourceKind

CONNECTORS = {
    SourceKind.RSS: RSSConnector,
    SourceKind.GOOGLE_NEWS: GoogleNewsConnector,
    SourceKind.MANUAL_URLS: ManualUrlConnector,
    SourceKind.NEWSLETTER_EMAIL: NewsletterEmailConnector,
    SourceKind.API: ApiConnector,
}

__all__ = [
    "ApiConnector",
    "BaseConnector",
    "CONNECTORS",
    "FetchContext",
    "GoogleNewsConnector",
    "ManualUrlConnector",
    "NewsletterEmailConnector",
    "RSSConnector",
]

