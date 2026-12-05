"""Extract the SHA-256 Subject Public Key Info (SPKI) pin from a PEM certificate or live host:port."""

import argparse
import base64
import hashlib
import socket
import ssl
import sys

from cryptography import x509
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


def extract_spki_from_pem(cert_path: str) -> bytes:
    """Load a PEM certificate file and return its SPKI DER bytes."""
    with open(cert_path, "rb") as f:
        pem_data = f.read()
    cert = x509.load_pem_x509_certificate(pem_data)
    return cert.public_key().public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)


def extract_spki_from_host(host: str, port: int, cafile: str | None = None) -> bytes:
    """Connect to host:port over TLS, retrieve the leaf cert in DER form, and return SPKI DER bytes."""
    context = ssl.create_default_context(cafile=cafile) if cafile else ssl._create_unverified_context()
    with socket.create_connection((host, port), timeout=10) as sock:
        with context.wrap_socket(sock, server_hostname=host) as ssock:
            der_cert = ssock.getpeercert(binary_form=True)
    if not der_cert:
        raise RuntimeError(f"No peer certificate received from {host}:{port}")
    cert = x509.load_der_x509_certificate(der_cert)
    return cert.public_key().public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract SPKI SHA-256 pin from a PEM certificate file or live host:port."
    )
    parser.add_argument(
        "target",
        help="Path to PEM certificate (e.g. server.crt) or live host:port (e.g. localhost:443)",
    )
    parser.add_argument(
        "--cafile",
        default=None,
        help="Optional CA certificate file to verify a live host:port connection",
    )
    args = parser.parse_args()

    if ":" in args.target and not args.target.endswith((".crt", ".pem", ".cer")):
        host, port_str = args.target.rsplit(":", 1)
        spki_bytes = extract_spki_from_host(host, int(port_str), cafile=args.cafile)
    else:
        spki_bytes = extract_spki_from_pem(args.target)

    digest = hashlib.sha256(spki_bytes).digest()
    b64_pin = base64.b64encode(digest).decode("ascii")
    hex_pin = digest.hex()

    print(f"Base64 (HPKP format): sha256//{b64_pin}")
    print(f"Hex (lowercase):      {hex_pin}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
