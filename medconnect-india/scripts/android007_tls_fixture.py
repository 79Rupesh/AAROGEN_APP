"""Issue short-lived TEST ONLY loopback certificates inside a caller-owned temporary directory."""
from datetime import datetime, timedelta, timezone
from ipaddress import ip_address
from pathlib import Path
import sys

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID


def create(directory):
    now = datetime.now(timezone.utc)
    root = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "TEST ONLY local CA")])
    for label in ("root", "current", "replacement", "expired", "wronghost"):
        ca = label == "root"
        key = root if ca else rsa.generate_private_key(public_exponent=65537, key_size=2048)
        subject = issuer if ca else x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, label)])
        cert = (x509.CertificateBuilder().subject_name(subject).issuer_name(issuer)
                .public_key(key.public_key()).serial_number(x509.random_serial_number())
                .not_valid_before(now-timedelta(days=2))
                .not_valid_after(now+timedelta(days=-1 if label == "expired" else 1))
                .add_extension(x509.BasicConstraints(ca=ca, path_length=0 if ca else None), True))
        if not ca:
            ip = "127.0.0.2" if label == "wronghost" else "127.0.0.1"
            cert = cert.add_extension(x509.SubjectAlternativeName([x509.IPAddress(ip_address(ip))]), False)
            path = directory/(label+".key")
            with path.open("xb") as output:
                path.chmod(0o600)
                output.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                               serialization.NoEncryption()))
        signed = cert.sign(root, hashes.SHA256())
        for suffix, enc in (("pem", serialization.Encoding.PEM), ("der", serialization.Encoding.DER)):
            with (directory/(label+"."+suffix)).open("xb") as output:
                output.write(signed.public_bytes(enc))


if __name__ == "__main__":
    create(Path(sys.argv[1]))
