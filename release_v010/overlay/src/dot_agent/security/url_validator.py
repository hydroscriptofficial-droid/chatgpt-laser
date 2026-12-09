"""Strict URL validation for public-web browsing (basic SSRF protection)."""
from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlsplit


class URLValidationError(ValueError):
    pass


class URLValidator:
    def __init__(self, *, allow_private_hosts: bool = False, resolver=None):
        # allow_private_hosts exists for local unit tests only. Production clients
        # must leave it disabled.
        self.allow_private_hosts = allow_private_hosts
        self.resolver = resolver or socket.getaddrinfo

    def validate(self, url: str) -> str:
        if not isinstance(url, str) or not url.strip():
            raise URLValidationError("URL is empty.")
        url = url.strip()
        if any(ord(ch) < 32 for ch in url):
            raise URLValidationError("URL contains control characters.")

        parts = urlsplit(url)
        scheme = parts.scheme.lower()
        if scheme not in {"http", "https"}:
            raise URLValidationError("Only http:// and https:// URLs are allowed.")
        if not parts.hostname:
            raise URLValidationError("URL must include a hostname.")
        if parts.username is not None or parts.password is not None:
            raise URLValidationError("URLs containing embedded credentials are blocked.")

        host = parts.hostname.rstrip(".").lower()
        if host in {"localhost", "localhost.localdomain"} or host.endswith(".localhost"):
            raise URLValidationError("Localhost addresses are blocked.")

        try:
            port = parts.port
        except ValueError as exc:
            raise URLValidationError("URL contains an invalid port.") from exc
        if port is not None and not (1 <= port <= 65535):
            raise URLValidationError("URL port is outside the valid range.")

        # IP literals can be checked directly; hostnames are resolved so private,
        # loopback, link-local and reserved destinations are rejected.
        addresses: set[str] = set()
        try:
            literal = ipaddress.ip_address(host.strip("[]"))
            addresses.add(str(literal))
        except ValueError:
            try:
                records = self.resolver(host, port or (443 if scheme == "https" else 80), type=socket.SOCK_STREAM)
            except OSError as exc:
                raise URLValidationError(f"Hostname could not be resolved: {host}") from exc
            for record in records:
                sockaddr = record[4]
                if sockaddr:
                    addresses.add(str(sockaddr[0]).split("%", 1)[0])

        if not addresses:
            raise URLValidationError("Hostname did not resolve to an IP address.")

        if not self.allow_private_hosts:
            for raw_address in addresses:
                try:
                    address = ipaddress.ip_address(raw_address)
                except ValueError as exc:
                    raise URLValidationError("Hostname returned an invalid IP address.") from exc
                if not address.is_global:
                    raise URLValidationError(
                        f"Non-public destination is blocked: {raw_address}"
                    )

        # Return a normalized URL without changing path/query semantics.
        return url
