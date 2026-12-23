"""TEST ONLY loopback services. Every key, profile, credential and log is per-run."""
from __future__ import annotations
from base64 import b64encode
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
import hashlib
from ipaddress import ip_address
import os
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import time

import httpx
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization as ser
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = "https://127.0.0.1:18443"


def clean_env():
    return {k:v for k,v in os.environ.items() if k.upper() in {
        "PATH","PATHEXT","WINDIR","SYSTEMROOT","COMSPEC","TEMP","TMP","HOME","HOMEDRIVE",
        "HOMEPATH","USERPROFILE","APPDATA","LOCALAPPDATA","PYTHONPATH","SYSTEMDRIVE"}}


def api_env():
    return clean_env() | {k:os.environ[k] for k in
        ("SECRET_KEY","OTP_PEPPER","DATABASE_URL","G2_TEST_SOURCE_KEY","G2_TEST_ACK_KEY")} | dict(
        ENVIRONMENT="testing", SMS_PROVIDER="mock", DEBUG="false", AAROGEN_INTEGRATION="TEST_ONLY",
        ALLOWED_HOSTS='["localhost","127.0.0.1"]', LOG_LEVEL="WARNING",
        CORS_ORIGINS='["https://127.0.0.1:18443","https://127.0.0.1:18444"]')


def issue(folder):
    now=datetime.now(timezone.utc)
    def cert(key, label, ca=None):
        name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,label)])
        issuer,signer=(ca[0].subject,ca[1]) if ca else (name,key)
        b=(x509.CertificateBuilder().subject_name(name).issuer_name(issuer).public_key(key.public_key())
           .serial_number(x509.random_serial_number()).not_valid_before(now-timedelta(minutes=5))
           .not_valid_after(now+timedelta(hours=4)).add_extension(x509.BasicConstraints(
               ca=not ca,path_length=0 if not ca else None),critical=True))
        b=b.add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()),critical=False)
        b=b.add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(signer.public_key()),critical=False)
        b=b.add_extension(x509.KeyUsage(digital_signature=True,content_commitment=False,
            key_encipherment=bool(ca),data_encipherment=False,key_agreement=False,key_cert_sign=not ca,
            crl_sign=not ca,encipher_only=False,decipher_only=False),critical=True)
        if ca:
            b=b.add_extension(x509.SubjectAlternativeName([x509.IPAddress(ip_address("127.0.0.1")),
                x509.DNSName("localhost")]),critical=False).add_extension(
                x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]),critical=False)
        return b.sign(signer,hashes.SHA256())
    signer=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    leaf=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    root=cert(signer,"AAROGEN ephemeral TEST ONLY")
    server=cert(leaf,"localhost",(root,signer))
    def pin(k):
        return b64encode(hashlib.sha256(k.public_key().public_bytes(ser.Encoding.DER,
            ser.PublicFormat.SubjectPublicKeyInfo)).digest()).decode()
    (folder/"medconnect.crt").write_bytes(server.public_bytes(ser.Encoding.PEM))
    (folder/"medconnect.key").write_bytes(leaf.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,ser.NoEncryption()))
    (folder/"root.pem").write_bytes(root.public_bytes(ser.Encoding.PEM))
    return pin(leaf)+","+pin(signer)


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        return sock.getsockname()[1]


def launch(stack:ExitStack, folder, name, cmd, env, cwd, url=None):
    log=stack.enter_context((folder/(name+".log")).open("w",encoding="utf-8"))
    p=subprocess.Popen(cmd,env=env,cwd=cwd,stdout=log,stderr=log,stdin=subprocess.DEVNULL)
    def stop():
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
    stack.callback(stop)
    if url:
        start=time.monotonic()
        with httpx.Client(trust_env=False,timeout=3) as client:
            while time.monotonic()-start<100 and p.poll() is None:
                try:
                    if client.get(url).status_code==200:
                        print("TEST ONLY ready",name,round(time.monotonic()-start,2),flush=True)
                        return p
                except httpx.HTTPError:
                    pass
                time.sleep(.3)
        for logline in (folder/(name+".log")).read_text(errors="replace").splitlines()[-22:]:
            if "input_value" not in logline and "://" not in logline and logline.startswith(("AssertionError:", "ValueError:", "RuntimeError:","NameError:","ModuleNotFoundError:","ImportError:","TypeError:","SyntaxError:")):
                print(logline[:145])
        raise RuntimeError("TEST ONLY failed readiness for "+name)
    return p


def wait_for_test_edge():
    """The Android driver and desktop client share one pinned loopback origin."""
    deadline = time.monotonic() + 600
    while True:
        with socket.socket() as probe:
            if sys.platform == "win32":
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            else:
                probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind(("127.0.0.1", 18443))
                return
            except OSError as exc:
                if (exc.errno not in {48, 98, 10048} and getattr(exc, "winerror", None) not in {10048, 10013}):
                    raise
                if time.monotonic() >= deadline:
                    raise RuntimeError("TEST ONLY HTTPS origin is busy") from exc
        time.sleep(2)


def start(stack,folder,port,web_port,*,next_port=None,qa_vault=False):
    """Launch only after a freshly migrated test cluster and an explicit test binary."""
    assert os.environ["ENVIRONMENT"]=="testing"
    wait_for_test_edge()
    folder.mkdir(exist_ok=False)
    (folder/"logs").mkdir()
    (folder/"temp").mkdir()
    if os.environ.get("BIFIX_DEVICE_RUN"):
        from integration_device import copy_tls
        pins=copy_tls(folder)
    else:
        pins=issue(folder)
    env=api_env()
    nginx=Path(os.environ["BIFIX_NGINX"]).resolve(strict=True)
    assert nginx.name.lower() in {"nginx","nginx.exe"}
    nest_port=free_port()
    launch(stack,folder,"nest",["node","dist/main.js"],clean_env() | dict(
        NEST_DATABASE_URL=os.environ["INTEGRATION_READER"],NEST_PORT=str(nest_port),
        NEST_HOST="127.0.0.1",ENVIRONMENT="testing",AAROGEN_INTEGRATION="TEST_ONLY"),
        ROOT/"backend-nest",f"http://127.0.0.1:{nest_port}/api/v1/health")
    setup = "app=create_app(); "
    if qa_vault:
        from urllib.parse import urlsplit
        db = urlsplit(env["DATABASE_URL"])
        if (os.environ.get("QA_FINAL_WEB") != "1" or db.hostname != "127.0.0.1"
                or db.path != "/aarogen_auth004_test" or db.username != "medconnect_app_user"):
            raise RuntimeError("Disposable QA web database required")
        # TEST ONLY. The existing vault fixture keeps keys and storage in this process.
        setup = ("sys.path.insert(0,'tests'); from vault_fixtures import services; "
                 "app=create_app(test_vault=services().vault); ")
    code=("import asyncio,sys,uvicorn; from app.integration import create_app; " + setup +
          f"s=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port={port},access_log=False,proxy_headers=False)); "
          "asyncio.run(s.serve(),loop_factory=asyncio.SelectorEventLoop) if sys.platform=='win32' else asyncio.run(s.serve())")
    launch(stack,folder,"api",[sys.executable,"-c",code],env,ROOT/"backend",f"http://127.0.0.1:{port}/api/v1/ready")
    conf=(ROOT/"infrastructure/docker/nginx/nginx.staging.conf").read_text()
    for old,new in [("backend:8000",f"127.0.0.1:{port}"),("backend-nest:4000",f"127.0.0.1:{nest_port}"),
                    ("frontend:3000",f"127.0.0.1:{next_port or free_port()}"),("vite:8080",f"127.0.0.1:{web_port}"),
                    ("/tmp/nginx.pid","logs/nginx.pid"),("/etc/nginx/certs/",""),
                    ("listen 184","listen 127.0.0.1:184"),("127.0.0.1:18080","127.0.0.1:"+str(free_port()))]:
        assert old in conf
        conf=conf.replace(old,new)
    (folder/"nginx.conf").write_text(conf)
    command=[str(nginx),"-p",folder.as_posix()+"/","-c","nginx.conf"]
    subprocess.run([*command,"-t"],cwd=folder,env=clean_env(),check=True,timeout=30)
    proc=launch(stack,folder,"edge",command,clean_env(),folder)
    def quit_edge():
        if proc.poll() is None:
            subprocess.run([*command,"-s","quit"],cwd=folder,env=clean_env(),timeout=15,check=True)
            proc.wait(timeout=20)
    stack.callback(quit_edge)
    tls=ssl.create_default_context(cafile=str(folder/"root.pem"))
    with httpx.Client(verify=tls,base_url=ORIGIN,timeout=8,trust_env=False) as client:
        for _ in range(100):
            if proc.poll() is not None:
                raise RuntimeError("NGINX exited")
            try:
                res=client.get("/api/v1/ready")
                if res.status_code!=200:
                    raise RuntimeError(f"Unexpected readiness status {res.status_code}")
                if res.status_code==200:
                    break
            except httpx.ConnectError as err:
                if "CERTIFICATE" in str(err):
                    raise RuntimeError("Local certificate failed strict validation") from err
            time.sleep(.2)
        else:
            raise RuntimeError("HTTPS unavailable")
        assert res.json()["database_connected"]
        assert res.headers["cache-control"]=="no-store" and len(res.headers["x-request-id"])==32
        assert "unsafe-eval" not in res.headers["content-security-policy"]
        assert "camera=(self)" in res.headers["permissions-policy"]
        assert client.get("/nest-health").status_code==200
        assert client.get("/api/v1/ready",headers={"Host":"invalid.test"}).status_code==421
        for path in ("/api/v1/lab-booking/me","/phr/patients/00000000-0000-0000-0000-000000000001/timeline",
                     "/sandbox/laboratories/00000000-0000-0000-0000-000000000001/branches"):
            status=client.get(path).status_code
            assert status in (401,403), (path,status)
        for path in ("/api/v1/phr/patients","/api/v1/sandbox/test","/api/v1/openapi.json",
                     "/lab-booking/me","/internal/worker","/docs","/openapi.json"):
            assert client.get(path).status_code==404,path
        print("TEST ONLY TLS verified, Nest reader, routes, host, cache and CSP passed",flush=True)
    return folder/"root.pem",pins
