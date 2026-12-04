"""Add the Umami analytics script to an app's HTML pages.

Turn it on per app (deploy/<app>/values-prod.yaml): add
``ciroh_portal_analytics.UmamiMiddleware`` to ``MIDDLEWARE`` and set the
``UMAMI_WEBSITE_ID`` env var to the app's website id in Umami
(https://umami.tethys.ciroh.org). Without the id it changes nothing.

It edits the response, so it also covers apps whose page templates don't extend
Tethys's base.html (the React apps), with no change in the app repo.
"""
import html
import os

DEFAULT_SCRIPT_URL = "https://umami.tethys.ciroh.org/script.js"


class UmamiMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        website_id = os.environ.get("UMAMI_WEBSITE_ID", "").strip()
        src = os.environ.get("UMAMI_SCRIPT_URL", DEFAULT_SCRIPT_URL)
        self.tag = (
            '<script defer src="{}" data-website-id="{}"></script>'.format(
                html.escape(src), html.escape(website_id)
            ).encode()
            if website_id
            else None
        )

    def __call__(self, request):
        response = self.get_response(request)
        # Only whole HTML pages: not JSON, files, tiles, streamed or compressed bodies.
        if (
            self.tag is None
            or response.streaming
            or response.status_code != 200
            or not response.get("Content-Type", "").startswith("text/html")
            or response.has_header("Content-Encoding")
        ):
            return response
        content = response.content
        head_end = content.find(b"</head>")
        if head_end != -1:
            response.content = content[:head_end] + self.tag + content[head_end:]
            if response.has_header("Content-Length"):
                response["Content-Length"] = str(len(response.content))
        return response
