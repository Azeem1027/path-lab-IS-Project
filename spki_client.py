"""Dedicated HTTPS client with SPKI Public Key Pinning (SHA-256) against MitM and rogue CAs."""

import argparse
import base64
import hashlib
import hmac
import socket
import ssl
from typing import Iterable, Optional

from cryptography import x509
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

# Replace with the Base64 ("sha256//...") or 64-char lowercase hex SPKI SHA-256 digest from extract_spki.py
PINNED_SPKI_SHA256 = "REPLACE_WITH_SERVER_SPKI_SHA256"
BACKUP_SPKI_SHA256: Optional[str] = None


class SPKIPinningError(Exception):
    """Raised when the server's SPKI SHA-256 digest does not match any pinned value."""


def _normalize_pin(pin: str) -> str:
    """Normalize pin format for constant-time comparison."""
    return pin.strip()


def _matches_any_pin(spki_digest: bytes, pins: Iterable[Optional[str]]) -> bool:
    """Check whether the computed SPKI SHA-256 digest matches any configured pin."""
    b64_digest = base64.b64encode(spki_digest).decode("ascii")
    prefixed_b64 = f"sha256//{b64_digest}"
    hex_digest = spki_digest.hex()

    for raw_pin in pins:
        if not raw_pin:
            continue
        pin = _normalize_pin(raw_pin)
        if (
            hmac.compare_digest(prefixed_b64, pin)
            or hmac.compare_digest(b64_digest, pin)
            or hmac.compare_digest(hex_digest, pin.lower())
        ):
            return True
    return False


def pinned_https_get(
    host: str,
    port: int = 443,
    path: str = "/",
    pins: Iterable[Optional[str]] = (PINNED_SPKI_SHA256, BACKUP_SPKI_SHA256),
    cafile: Optional[str] = None,
    timeout: float = 10.0,
) -> int:
    """
    Perform an HTTPS GET request after verifying the server's SPKI SHA-256 pin
    immediately upon TLS handshake completion, before sending any HTTP data.
    """
    context = ssl.create_default_context(cafile=cafile)
    context.minimum_version = ssl.TLSVersion.TLSv1_2

    with socket.create_connection((host, port), timeout=timeout) as sock:
        with context.wrap_socket(sock, server_hostname=host) as ssock:
            # 1. Retrieve peer certificate in binary DER form
            der_cert = ssock.getpeercert(binary_form=True)
            if not der_cert:
                ssock.close()
                raise SPKIPinningError("SPKI pin mismatch: possible MitM or rogue CA detected!")

            # 2. Parse DER certificate and extract exact SPKI bytes
            cert = x509.load_der_x509_certificate(der_cert)
            spki_bytes = cert.public_key().public_bytes(
                Encoding.DER, PublicFormat.SubjectPublicKeyInfo
            )

            # 3. Hash SPKI bytes with SHA-256
            spki_digest = hashlib.sha256(spki_bytes).digest()

            # 4 & 5. Constant-time pin comparison BEFORE sending any HTTP data
            if not _matches_any_pin(spki_digest, pins):
                ssock.close()
                raise SPKIPinningError(
                    "SPKI pin mismatch: possible MitM or rogue CA detected!"
                )

            # 6. Pin verified: safe to send HTTP request
            request_bytes = (
                f"GET {path} HTTP/1.1\r\n"
                f"Host: {host}:{port}\r\n"
                f"Connection: close\r\n"
                f"\r\n"
            ).encode("utf-8")
            ssock.sendall(request_bytes)

            response_head = ssock.recv(4096).decode("utf-8", errors="replace")
            status_line = response_head.splitlines()[0] if response_head else ""
            parts = status_line.split(" ", 2)
            status_code = int(parts[1]) if len(parts) >= 2 and parts[1].isdigit() else 0
            return status_code


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Verify SPKI Public Key Pinning against an HTTPS endpoint."
    )
    parser.add_argument("--host", default="localhost", help="Target hostname (default: localhost)")
    parser.add_argument("--port", type=int, default=443, help="Target port (default: 443)")
    parser.add_argument("--path", default="/", help="HTTP path to request (default: /)")
    parser.add_argument("--cafile", default=None, help="Path to Root/Intermediate CA PEM file")
    args = parser.parse_args()

    print(f"=== SPKI Pinning Demo against https://{args.host}:{args.port}{args.path} ===")

    # 1. Valid Pin Test
    try:
        status = pinned_https_get(
            host=args.host,
            port=args.port,
            path=args.path,
            pins=(PINNED_SPKI_SHA256, BACKUP_SPKI_SHA256),
            cafile=args.cafile,
        )
        print(f"[PASS] SPKI pin verified (HTTP {status})")
    except SPKIPinningError as exc:
        print(f"[FAIL] Valid Pin Test failed: {exc}")

    # 2. Rogue CA / MitM Simulation Test (mismatched SPKI hash)
    fake_spki_pin = "sha256//AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="
    try:
        pinned_https_get(
            host=args.host,
            port=args.port,
            path=args.path,
            pins=(fake_spki_pin,),
            cafile=args.cafile,
        )
        print("[FAIL] Rogue CA simulation was NOT blocked!")
    except SPKIPinningError as exc:
        print(f"[BLOCKED] SPKI pin mismatch ({exc})")
