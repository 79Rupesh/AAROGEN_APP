"""Run only inside the parity harness against disposable PostgreSQL and loopback TLS."""

from contextlib import ExitStack
from uuid import uuid4
import os
import subprocess
import json
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.models.patient import GlobalPatient
from app.models.user import User
from app.core.security import hash_password
from app.services import health_id_v1
from integration_stage import start, launch, free_port, clean_env, ROOT


def smoke(tmp_path, release):
    assert os.environ.get("ENVIRONMENT") == "testing"
    from urllib.parse import urlsplit

    url = urlsplit(os.environ["DATABASE_URL"])
    assert (
        url.hostname == "127.0.0.1"
        and url.path == "/aarogen_auth004_test"
        and url.username == "medconnect_app_user"
    )
    web = release / ("src/next-fixed/.next/standalone" if os.environ.get("QA_FINAL_WEB") == "1"
                     else "src/frontend/.next/standalone")
    vite = release / ("vite-accepted-r2" if os.environ.get("QA_FINAL_WEB") == "1" else "vite")
    if os.environ.get("PERF_WEB_TEST") in ("1","2"):
        assert os.environ.get("QA_FINAL_WEB") == "1"
        vite = release.parent / "performance-001/vite-phr"
    assert (web / "server.js").is_file() and (vite / "index.html").is_file()
    uid = uuid4().hex
    login = {"email": uid + "@example.com", "password": uuid4().hex + "Qa!"}
    engine = create_engine(os.environ["DATABASE_URL"])
    try:
        with Session(engine) as db, db.begin():
            patient = GlobalPatient(
                full_name="TEST ONLY",
                blind_index_phone=uid,
                permanent_patient_id=health_id_v1.generate(),
            )
            db.add(patient)
            db.flush()
            db.add(
                User(
                    full_name="TEST ONLY",
                    global_patient_id=patient.id,
                    email=login["email"],
                    password_hash=hash_password(login["password"]),
                    is_phone_verified=True,
                )
            )
    finally:
        engine.dispose()
    with ExitStack() as stack:
        port, nxt = free_port(), free_port()
        launch(
            stack,
            tmp_path,
            "release-vite",
            [
                "node",
                "node_modules/vite/bin/vite.js",
                "preview",
                "--outDir",
                str(vite),
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--strictPort",
            ],
            clean_env(),
            release / "src/frontend-vite",
            f"http://127.0.0.1:{port}/login",
        )
        launch(
            stack,
            tmp_path,
            "release-next",
            ["node", "server.js"],
            clean_env()
            | dict(HOSTNAME="127.0.0.1", PORT=str(nxt), NEXT_TELEMETRY_DISABLED="1"),
            web,
            f"http://127.0.0.1:{nxt}/",
        )
        ca, _ = start(stack, tmp_path / "release-tls", free_port(), port, next_port=nxt,
              qa_vault=os.environ.get("QA_FINAL_WEB") == "1")
        if os.environ.get("PERF_WEB_TEST") == "2":
            from performance002_edge import collect
            collect(ca,login)
            return
        subprocess.run(
            ["node", "e2e/release001-smoke.mjs"],
            input=json.dumps(login).encode(),
            check=True,
            cwd=ROOT / "frontend",
            env=clean_env(),
            timeout=240,
        )
        if os.environ.get("QA_FINAL_WEB") == "1":
            from base64 import b64encode
            from vault_fixtures import synthetic_pdf
            if os.environ.get("PERF_WEB_TEST") == "1":
                subprocess.run(
                    ["node", "e2e/performance001-recovery.mjs"],
                    input=json.dumps(login).encode(), check=True, cwd=ROOT / "frontend",
                    env=clean_env(), timeout=180,
                )
            pdf = b64encode(synthetic_pdf("TEST ONLY QA-FINAL-001")).decode("ascii")
            root = ROOT / "frontend/src/app"
            paths = [
                "/" + "/".join(p for p in file.parent.relative_to(root).parts
                               if not p.startswith("("))
                for file in sorted(root.rglob("page.tsx"))
            ]
            assert len(set(paths)) == len(paths)
            subprocess.run(
                ["node", "e2e/qa-final001.mjs"],
                input=json.dumps(dict(login, routes=paths, pdf=pdf)).encode(),
                check=True, cwd=ROOT / "frontend", env=clean_env(), timeout=1200,
            )
