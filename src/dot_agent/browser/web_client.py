"""Bounded HTTP client with redirect re-validation and no ambient proxy use."""
from __future__ import annotations

import urllib.error
import urllib.request
from dataclasses import dataclass
from urllib.parse import urljoin

from dot_agent.security.url_validator import URLValidator, URLValidationError


@dataclass
class FetchResponse:
    requested_url: str
    final_url: str
    status_code: int
    headers: object
    body: bytes
    truncated: bool = False


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class WebClient:
    def __init__(
        self,
        *,
        timeout: float = 15.0,
        max_bytes: int = 3 * 1024 * 1024,
        max_redirects: int = 5,
        validator: URLValidator | None = None,
        user_agent: str = "DOT-AI-Agent/0.1.0 (+public-web-reader)",
    ):
        self.timeout = timeout
        self.max_bytes = max_bytes
        self.max_redirects = max_redirects
        self.validator = validator or URLValidator()
        self.user_agent = user_agent
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), _NoRedirect()
        )

    def fetch(self, url: str) -> FetchResponse:
        requested_url = self.validator.validate(url)
        current_url = requested_url

        for redirect_count in range(self.max_redirects + 1):
            # Revalidate every redirect target. DNS checks reduce SSRF exposure,
            # although urllib's own resolver means this is not a DNS-pinning client.
            self.validator.validate(current_url)
            request = urllib.request.Request(
                current_url,
                headers={
                    "User-Agent": self.user_agent,
                    "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.1",
                    "Accept-Encoding": "identity",
                },
                method="GET",
            )
            try:
                response = self.opener.open(request, timeout=self.timeout)
                status = getattr(response, "status", response.getcode())
                headers = response.headers
                final_url = response.geturl()
                body, truncated = self._read_limited(response)
                response.close()
            except urllib.error.HTTPError as exc:
                status = exc.code
                headers = exc.headers
                final_url = current_url
                if status in {301, 302, 303, 307, 308}:
                    location = headers.get("Location") if headers else None
                    exc.close()
                    if not location:
                        raise RuntimeError(f"HTTP {status}: redirect has no Location header")
                    if redirect_count >= self.max_redirects:
                        raise RuntimeError("Too many redirects.")
                    current_url = urljoin(current_url, location)
                    self.validator.validate(current_url)
                    continue
                body, truncated = self._read_limited(exc)
                exc.close()
            except urllib.error.URLError as exc:
                reason = getattr(exc, "reason", exc)
                raise RuntimeError(f"Network request failed: {reason}") from exc
            except TimeoutError as exc:
                raise RuntimeError("Network request timed out.") from exc

            # Reject unexpected content types before attempting HTML parsing.
            content_type = (headers.get("Content-Type", "") if headers else "").lower()
            if content_type and not any(
                item in content_type for item in ("text/html", "application/xhtml+xml", "text/plain")
            ):
                raise RuntimeError(f"Unsupported content type: {content_type}")

            return FetchResponse(
                requested_url=requested_url,
                final_url=final_url,
                status_code=int(status),
                headers=headers,
                body=body,
                truncated=truncated,
            )

        raise RuntimeError("Too many redirects.")

    def _read_limited(self, response) -> tuple[bytes, bool]:
        body = response.read(self.max_bytes + 1)
        if len(body) > self.max_bytes:
            return body[: self.max_bytes], True
        return body, False

    @staticmethod
    def decode_body(response: FetchResponse) -> str:
        charset = None
        if response.headers:
            try:
                charset = response.headers.get_content_charset()
            except AttributeError:
                pass
        if not charset:
            charset = "utf-8"
        try:
            return response.body.decode(charset, errors="replace")
        except LookupError:
            return response.body.decode("utf-8", errors="replace")
