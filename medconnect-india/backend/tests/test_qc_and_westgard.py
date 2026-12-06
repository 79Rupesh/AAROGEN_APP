import uuid
import pytest
from httpx import AsyncClient
from app.core.database import AsyncSessionLocal
from app.models.user import User
from app.models.laboratory import Laboratory, LaboratoryMembership, LaboratoryRole
from session_helpers import issue_test_token
from app.core.security import hash_password
from app.services.qc_engine import WestgardQCEngine


def test_westgard_pure_rules_engine():
    mean = 100.0
    sd = 5.0

    # 1. In Control (Z = 0.4)
    status, violations = WestgardQCEngine.evaluate_rules(
        current_value=102.0, mean=mean, sd=sd, historical_z_scores=[0.1, -0.2]
    )
    assert status == "IN_CONTROL"
    assert len(violations) == 0

    # 2. 1_2s Warning Rule (Z = 2.2)
    status, violations = WestgardQCEngine.evaluate_rules(
        current_value=111.0, mean=mean, sd=sd, historical_z_scores=[0.1, 0.5]
    )
    assert status == "WARNING_1_2S"
    assert "1_2s" in violations[0]

    # 3. 1_3s Rejection Rule (Z = 3.4)
    status, violations = WestgardQCEngine.evaluate_rules(
        current_value=117.0, mean=mean, sd=sd, historical_z_scores=[0.1, 0.5]
    )
    assert status == "OUT_OF_CONTROL"
    assert "1_3s" in violations[0]

    # 4. 2_2s Rejection Rule (two consecutive > +2SD)
    status, violations = WestgardQCEngine.evaluate_rules(
        current_value=111.0, mean=mean, sd=sd, historical_z_scores=[2.1]
    )
    assert status == "OUT_OF_CONTROL"
    assert any("2_2s" in v for v in violations)

    # 5. R_4s Rejection Rule (consecutive difference >= 4.0 SD)
    status, violations = WestgardQCEngine.evaluate_rules(
        current_value=111.0, mean=mean, sd=sd, historical_z_scores=[-2.1]
    )
    assert status == "OUT_OF_CONTROL"
    assert any("R_4s" in v for v in violations)

    # 6. 10_x Rejection Rule (10 runs on positive side)
    history_10 = [0.5] * 9
    status, violations = WestgardQCEngine.evaluate_rules(
        current_value=103.0, mean=mean, sd=sd, historical_z_scores=history_10
    )
    assert status == "OUT_OF_CONTROL"
    assert any("10_x" in v for v in violations)


@pytest.mark.asyncio
async def test_qc_api_workflow_and_rls(client: AsyncClient):
    uid = uuid.uuid4().hex[:6]

    async with AsyncSessionLocal() as session:
        lab_a = Laboratory(name="QC Test Lab A", code=f"QC-A-{uid.upper()}", license_number="LIC-QC-01", is_active=True)
        lab_b = Laboratory(name="QC Test Lab B", code=f"QC-B-{uid.upper()}", license_number="LIC-QC-02", is_active=True)
        session.add_all([lab_a, lab_b])
        await session.flush()

        user_a = User(email=f"qc_tech_{uid}@lab-a.in", password_hash=hash_password("Pass123!"), full_name="QC Tech", is_active=True)
        session.add(user_a)
        await session.flush()

        session.add(LaboratoryMembership(laboratory_id=lab_a.id, user_id=user_a.id, role=LaboratoryRole.LAB_ADMIN))
        await session.commit()
        lab_a_id = str(lab_a.id)
        lab_b_id = str(lab_b.id)
        user_a_id = str(user_a.id)

    headers_a = {"Authorization": f"Bearer {await issue_test_token(subject=user_a_id, claims={'laboratory_id': lab_a_id})}"}

    # 1. Register QC Lot
    lot_payload = {
        "analyzer_serial": "SYS-XN1000-01",
        "parameter_code": "WBC",
        "control_level": "NORMAL",
        "lot_number": f"LOT-WBC-{uid}",
        "target_mean": 7.5,
        "target_sd": 0.3,
        "unit": "10^3/uL"
    }
    lot_res = await client.post(f"/api/v1/laboratories/{lab_a_id}/qc/lots", headers=headers_a, json=lot_payload)
    assert lot_res.status_code == 201, lot_res.text
    lot_data = lot_res.json()
    qc_lot_id = lot_data["id"]

    # 2. Run Normal In-Control measurement (Observed = 7.55, Target = 7.50)
    run1_res = await client.post(
        f"/api/v1/laboratories/{lab_a_id}/qc/runs",
        headers=headers_a,
        json={"qc_lot_id": qc_lot_id, "observed_value": 7.55, "operator_notes": "Morning QC Run 1"}
    )
    assert run1_res.status_code == 201
    run1 = run1_res.json()
    assert run1["status"] == "IN_CONTROL"
    assert run1["z_score"] == 0.17

    # 3. Run Out-Of-Control measurement triggering 1_3s rule (Observed = 8.6, Target = 7.5, SD = 0.3 -> Z = +3.67)
    run2_res = await client.post(
        f"/api/v1/laboratories/{lab_a_id}/qc/runs",
        headers=headers_a,
        json={"qc_lot_id": qc_lot_id, "observed_value": 8.60, "operator_notes": "Spike detected"}
    )
    assert run2_res.status_code == 201
    run2 = run2_res.json()
    assert run2["status"] == "OUT_OF_CONTROL"
    assert "1_3s" in run2["violated_rules"]

    # 4. Fetch Levey-Jennings plot points
    lj_res = await client.get(f"/api/v1/laboratories/{lab_a_id}/qc/lots/{qc_lot_id}/runs", headers=headers_a)
    assert lj_res.status_code == 200
    lj_runs = lj_res.json()
    assert len(lj_runs) == 2

    # 5. Cross-Tenant RLS Check: Lab A cannot query Lab B endpoint
    cross_res = await client.get(f"/api/v1/laboratories/{lab_b_id}/qc/lots", headers=headers_a)
    assert cross_res.status_code == 403
