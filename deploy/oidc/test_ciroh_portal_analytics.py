"""Tests for ciroh_portal_analytics. Not baked into the image.

Run with Django installed (the ciroh-tethys builder image has it):
    python -m pytest deploy/oidc/test_ciroh_portal_analytics.py
"""
import django
from django.conf import settings

if not settings.configured:
    settings.configure(DEFAULT_CHARSET="utf-8")
    django.setup()

from django.http import HttpResponse, JsonResponse, StreamingHttpResponse  # noqa: E402

import ciroh_portal_analytics  # noqa: E402

PAGE = b"<html><head><title>x</title></head><body></body></html>"
TAG = (b'<script defer src="https://umami.tethys.ciroh.org/script.js" '
       b'data-website-id="abc-123"></script>')


def run(monkeypatch, response, website_id="abc-123"):
    monkeypatch.setenv("UMAMI_WEBSITE_ID", website_id)
    monkeypatch.delenv("UMAMI_SCRIPT_URL", raising=False)
    return ciroh_portal_analytics.UmamiMiddleware(lambda request: response)(None)


def test_adds_script_before_head_end(monkeypatch):
    response = run(monkeypatch, HttpResponse(PAGE))
    assert response.content == PAGE.replace(b"</head>", TAG + b"</head>")


def test_updates_content_length(monkeypatch):
    page = HttpResponse(PAGE)
    page["Content-Length"] = str(len(PAGE))
    response = run(monkeypatch, page)
    assert response["Content-Length"] == str(len(response.content))


def test_no_website_id_changes_nothing(monkeypatch):
    assert run(monkeypatch, HttpResponse(PAGE), website_id="").content == PAGE


def test_leaves_json_alone(monkeypatch):
    response = run(monkeypatch, JsonResponse({"a": "</head>"}))
    assert TAG not in response.content


def test_leaves_errors_and_compressed_pages_alone(monkeypatch):
    assert run(monkeypatch, HttpResponse(PAGE, status=404)).content == PAGE
    gzipped = HttpResponse(PAGE)
    gzipped["Content-Encoding"] = "gzip"
    assert run(monkeypatch, gzipped).content == PAGE


def test_leaves_streaming_responses_alone(monkeypatch):
    response = run(monkeypatch, StreamingHttpResponse([PAGE], content_type="text/html"))
    assert b"".join(response.streaming_content) == PAGE
