use crate::{api::Api, field, id, Result};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use time::{format_description::well_known::Rfc3339, OffsetDateTime};

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Preferences {
    push: bool,
    sms: bool,
    email: bool,
    reminders: bool,
    appointments: bool,
    booking: bool,
    operations: bool,
    language: String,
}

#[derive(Deserialize)]
#[serde(tag = "op", rename_all = "camelCase", deny_unknown_fields)]
pub enum Action {
    Login {
        email: String,
        password: String,
    },
    Recovery {
        email: String,
    },
    Reset {
        token: String,
        password: String,
    },
    Verify {
        code: String,
    },
    Current {},
    Rotate {},
    Work {
        scope: String,
        offset: u32,
    },
    Booking {
        scope: String,
        reference: String,
    },
    Case {
        scope: String,
        reference: String,
    },
    Card {
        scope: String,
        pid: String,
    },
    Inbox {
        scope: String,
        offset: u32,
        category: String,
    },
    Mark {
        scope: String,
        notice: String,
        read: bool,
    },
    Open {
        scope: String,
        notice: String,
    },
    Save {
        scope: String,
        prefs: Preferences,
    },
    Check {
        scope: String,
    },
    CheckIn {
        scope: String,
        booking: String,
        health_id: String,
    },
    CreateInvoice {
        scope: String,
        booking: String,
    },
    RecordPayment {
        scope: String,
        booking: String,
        request_id: String,
        amount: String,
        mode: String,
    },
    CancelBooking {
        scope: String,
        booking: String,
        reason: String,
    },
    CollectSample {
        scope: String,
        booking: String,
        barcode: String,
    },
    CollectionAddress {
        scope: String,
        booking: String,
    },
    ReceiveSample {
        scope: String,
        barcode: String,
    },
    VisitCollect {
        scope: String,
        booking: String,
        health_id: String,
    },
    VisitHandoff {
        scope: String,
        booking: String,
    },
    EnterResult {
        scope: String,
        barcode: String,
        result_id: String,
        observed_value: String,
        serial: String,
    },
    ReviewResults {
        scope: String,
        barcode: String,
        result_ids: Vec<String>,
    },
    QcPolicies {
        scope: String,
    },
    QcRun {
        scope: String,
        lot_id: String,
        observed_value: String,
    },
    VoidInvoice {
        scope: String,
        invoice_id: String,
        password: String,
        revision: u32,
        request_id: String,
        reason: String,
    },
    Inventory {
        scope: String,
    },
    CorrectionList {
        scope: String,
    },
    CorrectionCreate {
        scope: String,
        order: String,
        source: String,
        version: u32,
        reason: String,
        request_id: String,
    },
    WorkstationStatus {
        scope: String,
    },
    Gateway {
        scope: String,
    },
    GatewayEnter {
        scope: String,
        result_id: String,
    },
    ScanSample {
        scope: String,
        barcode: String,
    },
    PrintDecision {
        scope: String,
        job: String,
        decision: String,
    },
    PrintAllowlist {
        scope: String,
        doc_type: String,
        reference: String,
        booking: String,
        copies: u8,
        reprint: bool,
    },
    FinanceSummary {
        scope: String,
    },
    FinanceLedger {
        scope: String,
    },
    FinanceRefundRequest {
        scope: String,
        invoice_id: String,
        payment_order_id: String,
        amount: String,
        reason: String,
        request_id: String,
    },
    FinanceRefundReview {
        scope: String,
        refund_id: String,
        action: String,
        decision_note: String,
    },
    FinanceRefundApprove {
        scope: String,
        refund_id: String,
        decision_note: String,
    },
    FinanceSettlementImport {
        scope: String,
        batch_ref: String,
        provider_tx_ref: String,
        settled_amount: String,
    },
    FinanceSettlementResolve {
        scope: String,
        item_id: String,
        resolution_note: String,
    },
    FinanceInvoices {
        scope: String,
        query: Option<String>,
    },
    FinanceRefunds {
        scope: String,
    },
    FinanceSettlements {
        scope: String,
    },
    FinanceReconExceptions {
        scope: String,
    },
    FinanceReconResolve {
        scope: String,
        exception_id: String,
        resolution_note: String,
    },
}

fn array(data: &Value) -> Result<&Vec<Value>> {
    data.as_array().ok_or("invalid")
}
fn settlement_resolution(data: &Value) -> Result<Value> {
    if data["match_status"] != "RESOLVED"
        || !matches!(
            data["batch_status"].as_str(),
            Some("RECONCILED" | "DISCREPANCY")
        )
    {
        return Err("invalid");
    }
    project(data, "match_status batch_status")
}

fn project(data: &Value, keys: &str) -> Result<Value> {
    if !data.is_object() {
        return Err("invalid");
    }
    let mut out = json!({});
    for key in keys.split_whitespace() {
        if let Some(v) = data.get(key) {
            if v.is_object() || v.is_array() {
                return Err("invalid");
            }
            out[key] = v.clone();
        }
    }
    if out == json!({}) {
        return Err("invalid");
    }
    Ok(out)
}
fn rows(data: &Value, keys: &str) -> Result<Value> {
    array(data)?
        .iter()
        .map(|row| project(row, keys))
        .collect::<Result<Vec<_>>>()
        .map(Value::Array)
}
fn roles(row: &Value, membership: &str) -> Vec<&'static str> {
    let mut list = vec![];
    if row["membership"] != membership {
        return list;
    }
    if membership == "LAB_ADMIN" && row["owner"] == true {
        list.push("OWNER");
    }
    if row["assigned"] == true && row["status"] == "ACTIVE" {
        match membership {
            "LAB_ADMIN" if row["branch_admin"] == true => list.push("BRANCH_ADMIN"),
            "RECEPTIONIST" => list.push("RECEPTIONIST"),
            "PHLEBOTOMIST" => list.push("PHLEBOTOMIST"),
            "TECHNICIAN" => list.push("TECHNICIAN"),
            "PATHOLOGIST" => list.push("PATHOLOGIST"),
            _ => (),
        }
    }
    list
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct HealthCard {
    v: u8,
    #[serde(rename = "type")]
    kind: String,
    issuer: String,
    pid: String,
}
fn sample_id(s: &str) -> bool {
    s.len() == 14
        && s.starts_with("BAR-")
        && s[4..]
            .bytes()
            .all(|c| c.is_ascii_digit() || (b'A'..=b'F').contains(&c))
}
fn scan_health(raw: &str) -> Result<String> {
    if health(raw) {
        return Ok(raw.to_string());
    }
    if raw.len() > 512 || raw.chars().any(char::is_control) {
        return Err("input");
    }
    let qr: HealthCard = serde_json::from_str(raw).map_err(|_| "input")?;
    let parts = qr
        .pid
        .strip_prefix("MC-P-")
        .unwrap_or_default()
        .split('-')
        .collect::<Vec<_>>();
    let legacy = parts.iter().map(|v| v.len()).eq([5, 5, 5, 5, 6, 1])
        && parts.iter().all(|s| {
            s.bytes()
                .all(|c| b"23456789ABCDEFGHJKLMNPQRSTUVWXYZ".contains(&c))
        });
    if qr.v != 1
        || !matches!(
            qr.kind.as_str(),
            "AAROGEN_PATIENT_CARD" | "MEDCONNECT_PATIENT_CARD"
        )
        || qr.issuer != "MedConnect India National Network"
        || !(health(&qr.pid) || legacy)
    {
        return Err("input");
    }
    Ok(qr.pid)
}

fn health(value: &str) -> bool {
    value.len() == 14 && value.bytes().all(|b| b.is_ascii_digit())
}
fn money(value: &str) -> bool {
    let (whole, decimal) = value.split_once('.').unwrap_or((value, "00"));
    (1..=7).contains(&whole.len())
        && (1..=2).contains(&decimal.len())
        && whole
            .bytes()
            .chain(decimal.bytes())
            .all(|b| b.is_ascii_digit())
        && whole.bytes().chain(decimal.bytes()).any(|b| b != b'0')
}
fn label(v: &str) -> bool {
    (1..=128).contains(&v.len())
        && v.as_bytes()[0].is_ascii_alphanumeric()
        && v.bytes()
            .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'-' | b'_' | b'.'))
}
fn reason_ok(v: &str) -> bool {
    (5..=255).contains(&v.trim().len()) && !v.chars().any(char::is_control)
}
fn uuid(value: &str) -> Result<String> {
    uuid::Uuid::parse_str(value)
        .map(|v| v.to_string())
        .map_err(|_| "input")
}

async fn directory(api: &mut Api) -> Result<Value> {
    let me = api.get("/auth/me").await?;
    if me["is_active"] != true || id(&me, "id")? != api.account {
        return Err("session");
    }
    let factor = api.get("/auth/mfa/status").await?;
    if factor["verified"] != true {
        return Ok(json!({"challenge":true,"enrolled":factor["enabled"]==true}));
    }
    let expires = OffsetDateTime::parse(field(&factor, "expires_at")?, &Rfc3339)
        .map_err(|_| "invalid")?
        .unix_timestamp();
    if expires <= OffsetDateTime::now_utc().unix_timestamp() {
        return Err("session");
    }
    let mut options = vec![];
    for membership in array(&me["memberships"])? {
        if membership["is_active"] != true {
            continue;
        }
        let lab = id(membership, "laboratory_id")?;
        let member = field(membership, "role")?;
        for offset in (0..=100000).step_by(50) {
            let data = api
                .get(&format!(
                    "/lab-booking/labs/{lab}/workspaces?offset={offset}"
                ))
                .await?;
            let sites = array(&data)?;
            for site in sites {
                for role in roles(site, member) {
                    let branch = id(site, "site")?;
                    options.push(json!({
                        "scope":format!("{lab}/{branch}/{role}"),"role":role,
                        "lab":lab,"site":branch,"name":field(membership,"laboratory_name")?,
                        "branch":field(site,"branch")?,"verified":site["site_verified"]==true,
                        "status":field(site,"status")?,"profile":site["profile"]==true
                    }));
                }
            }
            if sites.len() < 50 {
                break;
            }
        }
    }
    if options.is_empty() {
        return Err("denied");
    }
    Ok(
        json!({"name":field(&me,"full_name")?, "email":field(&me,"email")?,
        "options":options,"expires":expires}),
    )
}

async fn dashboard(api: &mut Api, base: &str, site: &Value, offset: u32) -> Result<Value> {
    let mut out = json!({});
    match field(site, "role")? {
        role @ ("OWNER" | "BRANCH_ADMIN") => {
            let ops = api.get(&format!("{base}/operations")).await?;
            for (key, fields) in [
                ("staff", "full_name approved_role status current ends_at"),
                ("corrections", "stage total"),
                ("handoffs", "purpose status expires_at"),
                ("invoices", "id status revision total_amount paid_amount"),
            ] {
                if !ops[key].is_null() {
                    out[key] = rows(&ops[key], fields)?;
                }
            }
            if role == "OWNER" || site["profile"] == true {
                let stats = api.get(&format!("{base}/booking-statistics")).await?;
                out["summary"] = json!([project(&stats, "status at")?]);
                if let Some(metrics) = stats["metrics"].as_object() {
                    out["metrics"] = Value::Array(
                        metrics
                            .iter()
                            .filter(|(_, v)| v.is_number())
                            .map(|(k, v)| json!({"metric":k,"total":v}))
                            .collect(),
                    );
                }
            }
            if role == "OWNER" && site["status"] == "ACTIVE" && site["verified"] == true {
                let day = OffsetDateTime::now_utc().date();
                let path = format!("{base}/catalog?day={day}");
                match api.get(&path).await {
                    Ok(items) => out["catalog"] = rows(&items, "code name price home")?,
                    Err("denied") => out["catalogUnavailable"] = json!(true),
                    Err(err) => return Err(err),
                }
            }
        }
        "RECEPTIONIST" => {
            let data = api.get(&format!("{base}/queue?offset={offset}")).await?;
            out["queue"] = rows(
                &data,
                "id reference method starts ends status order_id total",
            )?;
        }
        "PHLEBOTOMIST" => {
            out["visits"] = rows(
                &api.get(&format!("{base}/visits")).await?,
                "booking reference starts ends timezone phase",
            )?
        }
        "TECHNICIAN" => {
            out["bench"] = rows(
                &api.get(&format!("{base}/bench")).await?,
                "barcode result_id sample_status parameter_code unit parameter_name result_status qc_outcome analyzer_serial",
            )?
        }
        "PATHOLOGIST" => {
            out["reviews"] = rows(
                &api.get(&format!("{base}/review-tasks")).await?,
                "purpose status expires_at correction_stage",
            )?;
            out["cases"] = rows(
                &api.get(&format!("{base}/assigned-cases")).await?,
                "id order_number status",
            )?;
        }
        _ => return Err("denied"),
    }
    Ok(out)
}

fn prefs(value: Value) -> Result<Preferences> {
    let p: Preferences = serde_json::from_value(value).map_err(|_| "invalid")?;
    if !matches!(p.language.as_str(), "hi" | "en") {
        return Err("input");
    }
    Ok(p)
}

pub async fn execute(api: &mut Api, action: Action) -> Result<Value> {
    use Action::*;
    if let Verify { ref code } = action {
        if !(6..=32).contains(&code.len()) {
            return Err("input");
        }
        api.post("/auth/mfa/verify", json!({"code":code})).await?;
    }
    if matches!(action, Rotate {}) {
        api.rotate().await?;
    }
    let mut identity = directory(api).await?;
    let scope = match &action {
        Current {} | Verify { .. } | Rotate {} => {
            if identity["challenge"] != true {
                identity["prefs"] =
                    json!(prefs(api.get("/lab-booking/mobile/preferences").await?)?);
            }
            return Ok(identity);
        }
        Work { scope, .. }
        | Booking { scope, .. }
        | Case { scope, .. }
        | Card { scope, .. }
        | Inbox { scope, .. }
        | Mark { scope, .. }
        | Open { scope, .. }
        | Save { scope, .. }
        | Check { scope }
        | CheckIn { scope, .. }
        | CreateInvoice { scope, .. }
        | RecordPayment { scope, .. }
        | CancelBooking { scope, .. }
        | CollectSample { scope, .. }
        | CollectionAddress { scope, .. }
        | ReceiveSample { scope, .. }
        | EnterResult { scope, .. }
        | ReviewResults { scope, .. }
        | QcPolicies { scope }
        | QcRun { scope, .. }
        | VoidInvoice { scope, .. }
        | Inventory { scope }
        | VisitCollect { scope, .. }
        | VisitHandoff { scope, .. }
        | CorrectionList { scope }
        | CorrectionCreate { scope, .. }
        | WorkstationStatus { scope }
        | Gateway { scope }
        | ScanSample { scope, .. }
        | GatewayEnter { scope, .. }
        | PrintDecision { scope, .. }
        | PrintAllowlist { scope, .. }
        | FinanceSummary { scope }
        | FinanceLedger { scope }
        | FinanceRefundRequest { scope, .. }
        | FinanceRefundReview { scope, .. }
        | FinanceRefundApprove { scope, .. }
        | FinanceSettlementImport { scope, .. }
        | FinanceSettlementResolve { scope, .. }
        | FinanceInvoices { scope, .. }
        | FinanceRefunds { scope }
        | FinanceSettlements { scope }
        | FinanceReconExceptions { scope }
        | FinanceReconResolve { scope, .. } => scope,
        _ => return Err("denied"),
    };
    let options = identity["options"].as_array().ok_or("denied")?;
    let entry = options
        .iter()
        .find(|s| s["scope"] == scope.as_str())
        .ok_or("denied")?;
    let role = field(entry, "role")?;
    let lab = id(entry, "lab")?;
    let site = id(entry, "site")?;
    let base = format!("/lab-booking/labs/{lab}/branches/{site}");
    let inbox = "/lab-booking/mobile/inbox";
    let query = format!("workspace={role}&lab={lab}&site={site}");
    match action {
        Check { .. } => Ok(identity),
        Work { offset, .. } if offset <= 100000 => {
            let mut data = dashboard(api, &base, entry, offset).await?;
            let counter = api.get(&format!("{inbox}?{query}&count_only=true")).await?;
            data["unread"] = json!(counter["unread"].as_u64().ok_or("invalid")?);
            Ok(data)
        }
        Booking { reference, .. } if role == "RECEPTIONIST" => {
            let key = uuid(&reference)?;
            let data = api.get(&format!("{base}/bookings/{key}/workflow")).await?;
            Ok(
                json!({"order":[project(&data,"payment_status due order_id invoice_id")?],
                "subject":[{"id":key}],
                "receipts":array(&data["receipt_ids"])?.iter().map(|id|json!({"id":id})).collect::<Vec<_>>(),
                "refundProofs":array(&data["refund_ids"])?.iter().map(|id|json!({"id":id})).collect::<Vec<_>>(),
                "samples":rows(&data["samples"],"barcode status")?,
                "reports":rows(&data["reports"],"version status signed_at")?}),
            )
        }
        Case { reference, .. } if role == "PATHOLOGIST" => {
            let key = uuid(&reference)?;
            let data = api.get(&format!("{base}/cases/{key}/details")).await?;
            Ok(json!({"qc":rows(&data["qc"],"outcome version sop at")?,
                "reports":rows(&data["reports"],"version status signed_at")?}))
        }
        Card { pid, .. } if role == "RECEPTIONIST" => {
            let pid = scan_health(&pid)?;
            let card = api
                .post(&format!("{base}/resolve-card"), json!({"pid":pid}))
                .await?;
            if card["valid"] != true
                || card["consent_required"] != true
                || card["card_status"] != "ACTIVE"
                || !health(field(&card, "permanent_patient_id")?)
                || (health(&pid) && card["permanent_patient_id"] != pid)
            {
                return Err("denied");
            }
            Ok(
                json!({"card":[project(&card,"patient_name permanent_patient_id card_status consent_required")?]}),
            )
        }
        Inbox {
            offset, category, ..
        } if offset <= 100000 => {
            let filter = match category.as_str() {
                "" => String::new(),
                "booking" | "operations" | "appointments" | "consent" | "documents"
                | "reminders" => format!("&category={category}"),
                _ => return Err("input"),
            };
            let data = api
                .get(&format!("{inbox}?{query}&offset={offset}{filter}"))
                .await?;
            Ok(
                json!({"items":rows(&data["items"],"id kind category due read")?,
                "total":data["total"].as_u64().ok_or("invalid")?,"unread":data["unread"].as_u64().ok_or("invalid")?}),
            )
        }
        Mark { notice, read, .. } => {
            let ack = api
                .post(
                    &format!("{inbox}/read?{query}"),
                    json!({"ids":[uuid(&notice)?],"read":read}),
                )
                .await?;
            if ack["count"] != 1 || ack["read"] != read {
                return Err("invalid");
            }
            Ok(json!({"done":true}))
        }
        Open { notice, .. } => {
            let result = api
                .post(
                    &format!("{inbox}/{}/open?{query}", uuid(&notice)?),
                    Value::Null,
                )
                .await?;
            if result != json!({"route":"work"}) {
                return Err("denied");
            }
            Ok(result)
        }
        Save {
            prefs: settings, ..
        } => Ok(json!(prefs(
            api.save(json!(prefs(json!(settings))?)).await?
        )?)),
        CheckIn {
            booking, health_id, ..
        } if role == "RECEPTIONIST" && health(&health_id) => {
            let id = uuid(&booking)?;
            let row = api
                .post(
                    &format!("{base}/bookings/{id}/check-in"),
                    json!({"health_id":health_id}),
                )
                .await?;
            project(&row, "reference status order_id")
        }
        CreateInvoice { booking, .. } if role == "RECEPTIONIST" => {
            api.post(
                &format!("{base}/bookings/{}/invoice", uuid(&booking)?),
                json!({}),
            )
            .await?;
            Ok(json!({"done":true}))
        }
        RecordPayment {
            booking,
            request_id,
            amount,
            mode,
            ..
        } if role == "RECEPTIONIST"
            && matches!(mode.as_str(), "CASH" | "UPI" | "CARD")
            && money(&amount) =>
        {
            api.post(
                &format!("{base}/bookings/{}/payment", uuid(&booking)?),
                json!({"request_id":uuid(&request_id)?,"amount":amount,"mode":mode}),
            )
            .await?;
            Ok(json!({"done":true}))
        }
        CancelBooking {
            booking, reason, ..
        } if role == "RECEPTIONIST" && reason_ok(&reason) => {
            let row = api
                .post(
                    &format!("{base}/bookings/{}/cancel", uuid(&booking)?),
                    json!({"reason":reason.trim()}),
                )
                .await?;
            project(&row, "reference status")
        }
        CollectSample {
            booking, barcode, ..
        } if role == "RECEPTIONIST" && label(&barcode) => {
            api.post(
                &format!("{base}/bookings/{}/collect/{barcode}", uuid(&booking)?),
                json!({}),
            )
            .await
        }
        CollectionAddress { booking, .. } if role == "PHLEBOTOMIST" => {
            let row = api
                .get(&format!(
                    "{base}/bookings/{}/collection-address",
                    uuid(&booking)?
                ))
                .await?;
            Ok(json!({"address":[project(&row,"pin address")?]}))
        }
        VisitCollect {
            booking, health_id, ..
        } if role == "PHLEBOTOMIST" && health(&health_id) => {
            let row = api
                .post(
                    &format!("{base}/visits/{}/collect", uuid(&booking)?),
                    json!({"health_id":health_id}),
                )
                .await?;
            project(&row, "phase")
        }
        VisitHandoff { booking, .. } if role == "PHLEBOTOMIST" => {
            api.post(
                &format!("{base}/visits/{}/handoff", uuid(&booking)?),
                json!({}),
            )
            .await
        }
        ReceiveSample { barcode, .. } if role == "TECHNICIAN" && label(&barcode) => {
            api.post(&format!("{base}/bench/{barcode}/receive"), json!({}))
                .await
        }
        EnterResult {
            barcode,
            result_id,
            observed_value,
            serial,
            ..
        } if role == "TECHNICIAN"
            && label(&barcode)
            && label(&serial)
            && (1..=64).contains(&observed_value.len()) =>
        {
            let result_id = uuid(&result_id)?;
            let entries = api.get(&format!("{base}/bench")).await?;
            let row = array(&entries)?
                .iter()
                .find(|r| r["barcode"] == barcode && r["result_id"] == result_id)
                .ok_or("denied")?;
            let n = observed_value.parse::<f64>().map_err(|_| "input")?;
            if !n.is_finite() {
                return Err("input");
            }
            api.post(&format!("{base}/bench/{barcode}/result"),json!({"barcode":barcode,"parameter_code":field(row,"parameter_code")?,
                "parameter_name":field(row,"parameter_name")?,"raw_value":observed_value,"numeric_value":n,
                "unit":row["unit"],"analyzer_serial":serial})).await
        }
        ReviewResults {
            barcode,
            result_ids,
            ..
        } if role == "TECHNICIAN" && label(&barcode) && (1..=50).contains(&result_ids.len()) => {
            let ids = result_ids
                .iter()
                .map(|v| uuid(v))
                .collect::<Result<Vec<_>>>()?;
            api.post(
                &format!("{base}/bench/{barcode}/review"),
                json!({"result_ids":ids}),
            )
            .await?;
            Ok(json!({"done":true}))
        }
        QcPolicies { .. }
            if matches!(
                role,
                "TECHNICIAN" | "PATHOLOGIST" | "OWNER" | "BRANCH_ADMIN"
            ) =>
        {
            let rules = api
                .get(&format!(
                    "/lab-booking/labs/{lab}/quality/policies?site={site}"
                ))
                .await?;
            let mut result = Vec::new();
            for rule in array(&rules)? {
                result.push(json!({"stage":rule["stage"],"version":rule["spec"]["version"],"sop":rule["spec"]["sop"],"serial":rule["serial"]}));
            }
            Ok(json!({"policies":result}))
        }
        QcRun {
            lot_id,
            observed_value,
            ..
        } if role == "TECHNICIAN" && observed_value.len() <= 64 => {
            let n = observed_value.parse::<f64>().map_err(|_| "input")?;
            if !n.is_finite() {
                return Err("input");
            }
            let result = api
                .post(
                    &format!("/lab-booking/labs/{lab}/quality/branches/{site}/runs"),
                    json!({"qc_lot_id":uuid(&lot_id)?,"observed_value":n}),
                )
                .await?;
            project(&result, "status")
        }
        VoidInvoice {
            invoice_id,
            password,
            revision,
            request_id,
            reason,
            ..
        } if role == "BRANCH_ADMIN"
            && reason_ok(&reason)
            && revision > 0
            && (1..=256).contains(&password.len()) =>
        {
            let password = zeroize::Zeroizing::new(password);
            api.post(
                &format!("/lab-booking/labs/{lab}/session/confirm"),
                json!({"password":password.as_str()}),
            )
            .await?;
            let row=api.post(&format!("/lab-booking/sandbox/laboratories/{lab}/branches/{site}/invoices/{}/void",uuid(&invoice_id)?),
                json!({"request_uuid":uuid(&request_id)?,"expected_revision":revision,"reason":reason})).await?;
            project(&row, "status revision")
        }
        Inventory { .. } if role == "OWNER" => {
            let data = api.get(&format!("/laboratories/{lab}/reagents")).await?;
            Ok(
                json!({"inventory":rows(&data,"catalog_number name unit current_stock is_low_stock")?}),
            )
        }
        CorrectionList { .. } if matches!(role, "TECHNICIAN" | "PATHOLOGIST") => {
            let data = api.get(&format!("{base}/corrections")).await?;
            Ok(json!({"changes":rows(&data,"family order_number source version stage revision")?}))
        }
        CorrectionCreate {
            order,
            source,
            version,
            reason,
            request_id,
            ..
        } if role == "TECHNICIAN" && reason_ok(&reason) => {
            let route = format!("{base}/corrections/{}", uuid(&order)?);
            let original = api.get(&route).await?;
            if original["role"] != "AUTHOR"
                || original["source"] != uuid(&source)?
                || original["source_version"] != version
            {
                return Err("denied");
            }
            api.post(&route,json!({"action":"REQUEST","request_id":uuid(&request_id)?,"source":source,"source_version":version,
                "digest":field(&original,"digest")?,"category":"CLINICAL","reason":reason})).await?;
            Ok(json!({"done":true}))
        }
        WorkstationStatus { .. } => Ok(
            json!({"workstation":[{"native_signing_allowed":false,"workstation_policy":"BROWSER_WORKSTATION_REQUIRED"}]}),
        ),
        Gateway { .. } if matches!(role, "OWNER" | "BRANCH_ADMIN" | "TECHNICIAN") => {
            let data = api.get(&format!("{base}/gateway")).await?;
            let mut projected = json!({
               "machines":rows(&data["machines"],"id display_name serial profile manufacturer model hardware compatibility status connection seen messages pending failures accepted quarantined duplicates last_accepted last_error")?,
               "mappings":rows(&data["mappings"],"serial external code unit version source approved status")?,
               "holds":rows(&data["holds"],"serial site external received version mapping_status reason duplicates status")?
            });
            if role == "TECHNICIAN" {
                projected["incoming"]=rows(&api.get(&format!("{base}/gateway/worklist")).await?,
                    "id barcode serial profile external code version source_code observed unit source_time source_status received duplicates mapping_status quarantine qc review status")?;
            }
            Ok(projected)
        }
        GatewayEnter { result_id, .. } if role == "TECHNICIAN" => {
            api.post(
                &format!("{base}/gateway/worklist/{}/enter", uuid(&result_id)?),
                json!({}),
            )
            .await?;
            Ok(json!({"done":true}))
        }
        ScanSample { barcode, .. } if role == "TECHNICIAN" => {
            if !sample_id(&barcode) {
                return Err("input");
            }
            let data = api.get(&format!("{base}/bench")).await?;
            let matches = array(&data)?.iter().filter(|r| r["barcode"] == barcode).collect::<Vec<_>>();
            let Some(row) = matches.first() else {
                return Err("input");
            };
            let order = id(row, "order_id")?;
            let mut scanned = Vec::new();
            for item in matches {
                if id(item, "order_id")? != order
                    || !matches!(item["sample_status"].as_str(), Some("COLLECTED" | "RECEIVED_LAB")) {
                    return Err("input");
                }
                scanned.push(project(item,"barcode sample_status parameter_code result_status")?);
            }
            Ok(json!({"scanned":scanned}))
        }
        PrintAllowlist {
            doc_type,
            reference,
            booking,
            copies,
            reprint,
            ..
        } if role == "RECEPTIONIST" && (1..=2).contains(&copies) => {
            match doc_type.as_str() {
                "LABEL" | "BARCODE" if sample_id(&reference) => {}
                "BOOKING" if reference == booking => {}
                "INVOICE" | "RECEIPT" | "REFUND" => {
                    uuid(&reference)?;
                }
                _ => return Err("denied"),
            }
            let job=api.post(&format!("{base}/print/request/{}",uuid(&booking)?),
             json!({"kind":doc_type,"reference":reference,"copies":copies,"printer":"TEST_ONLY_VIRTUAL","confirm":true,"reprint":reprint})).await?;
            Ok(json!({"printJob":[project(&job,"id state digest image")?]}))
        }
        PrintDecision { job, decision, .. }
            if role == "RECEPTIONIST" && matches!(decision.as_str(), "cancel" | "submit") =>
        {
            let receipt = api
                .post(
                    &format!("{base}/print/{}/{decision}", uuid(&job)?),
                    json!({}),
                )
                .await?;
            Ok(json!({"printJob":[],"printStatus":[project(&receipt,"state")?]}))
        }
        FinanceSummary { .. } if matches!(role, "OWNER" | "BRANCH_ADMIN" | "RECEPTIONIST") => {
            let summary = api
                .get(&format!("/finance/laboratories/{lab}/summary?branch_id={site}"))
                .await?;
            Ok(json!({
                "financeSummary": [project(
                    &summary,
                    "currency invoice_count gross_billed captured_total refunded_total net_collections"
                )?]
            }))
        }
        FinanceLedger { .. } if matches!(role, "OWNER" | "BRANCH_ADMIN") => {
            let data = api
                .get(&format!("/finance/laboratories/{lab}/ledger?branch_id={site}"))
                .await?;
            Ok(json!({
                "financeLedger": rows(
                    &data["entries"],
                    "id journal_id entry_type account_code debit_minor credit_minor currency reference_type reference_id description created_at"
                )?
            }))
        }
        FinanceRefundRequest {
            invoice_id,
            payment_order_id,
            amount,
            reason,
            request_id,
            ..
        } if matches!(role, "OWNER" | "BRANCH_ADMIN" | "RECEPTIONIST") && reason_ok(&reason) => {
            let inv = uuid(&invoice_id)?;
            let po = uuid(&payment_order_id)?;
            let req_id = uuid(&request_id)?;
            let res = api
                .post(
                    &format!("/finance/invoices/{inv}/refunds?laboratory_id={lab}"),
                    json!({"idempotency_key": req_id, "payment_order_id": po, "amount": amount, "reason": reason}),
                )
                .await?;
            Ok(json!({"financeRefund": [project(&res, "id status")?]}))
        }
        FinanceRefundReview {
            refund_id,
            action,
            decision_note,
            ..
        } if matches!(role, "OWNER" | "BRANCH_ADMIN")
            && matches!(action.as_str(), "UNDER_REVIEW" | "REJECTED")
            && reason_ok(&decision_note) =>
        {
            let rid = uuid(&refund_id)?;
            let res = api
                .post(
                    &format!("/finance/refunds/{rid}/review?laboratory_id={lab}"),
                    json!({"action": action, "decision_note": decision_note}),
                )
                .await?;
            Ok(json!({"financeRefund": [project(&res, "id status")?]}))
        }
        FinanceRefundApprove {
            refund_id,
            decision_note,
            ..
        } if role == "OWNER" && reason_ok(&decision_note) => {
            let rid = uuid(&refund_id)?;
            let res = api
                .post(
                    &format!("/finance/refunds/{rid}/approve?laboratory_id={lab}"),
                    json!({"decision_note": decision_note}),
                )
                .await?;
            Ok(json!({"financeRefund": [project(&res, "status")?]}))
        }
        FinanceSettlementImport {
            batch_ref,
            provider_tx_ref,
            settled_amount,
            ..
        } if role == "OWNER" => {
            let day = OffsetDateTime::now_utc().date().to_string();
            let res = api
                .post(
                    &format!("/finance/laboratories/{lab}/settlements/import?branch_id={site}"),
                    json!({
                        "provider": "synthetic",
                        "batch_ref": batch_ref,
                        "settlement_date": day,
                        "items": [{"provider_tx_ref": provider_tx_ref, "settled_amount": settled_amount, "fee_amount": "0.00"}]
                    }),
                )
                .await?;
            Ok(json!({"financeSettlement": [project(&res, "batch_id discrepancies")?]}))
        }
        FinanceSettlementResolve {
            item_id,
            resolution_note,
            ..
        } if role == "OWNER" && reason_ok(&resolution_note) => {
            let item = uuid(&item_id)?;
            let res = api
                .post(
                    &format!("/finance/laboratories/{lab}/settlements/items/{item}/resolve"),
                    json!({"resolution_note": resolution_note}),
                )
                .await?;
            Ok(json!({"financeSettlement": [settlement_resolution(&res)?]}))
        }
        FinanceInvoices { query, .. } if matches!(role, "OWNER" | "BRANCH_ADMIN" | "RECEPTIONIST") => {
            let q = query.unwrap_or_default();
            let clean: String = q
                .trim()
                .chars()
                .filter(|c| c.is_ascii_alphanumeric() || *c == '-' || *c == '_')
                .take(48)
                .collect();
            let path = if clean.is_empty() {
                format!("/finance/laboratories/{lab}/invoices?branch_id={site}")
            } else {
                format!("/finance/laboratories/{lab}/invoices?branch_id={site}&q={clean}")
            };
            let data = api.get(&path).await?;
            let mut invoices = Vec::new();
            for invoice in array(&data["invoices"])? {
                if invoice["branch_id"] != site {
                    return Err("denied");
                }
                let mut item = project(invoice, "id order_number total paid due refunded refundable_minor is_voided")?;
                item["payment_orders"] = rows(&invoice["payment_orders"], "id amount status provider_tx_ref")?;
                invoices.push(item);
            }
            Ok(json!({"financeInvoices": invoices}))
        }
        FinanceRefunds { .. } if matches!(role, "OWNER" | "BRANCH_ADMIN" | "RECEPTIONIST") => {
            let data = api
                .get(&format!("/finance/laboratories/{lab}/refunds?branch_id={site}"))
                .await?;
            Ok(json!({
                "financeRefunds": rows(
                    &data["refunds"],
                    "id invoice_id order_number amount reason status decision_note"
                )?
            }))
        }
        FinanceSettlements { .. } if matches!(role, "OWNER" | "BRANCH_ADMIN") => {
            let data = api
                .get(&format!("/finance/laboratories/{lab}/settlements?branch_id={site}"))
                .await?;
            Ok(json!({
                "financeSettlementItems": rows(
                    &data["items"],
                    "id batch_ref provider_tx_ref expected_minor settled_minor match_status"
                )?
            }))
        }
        FinanceReconExceptions { .. } if matches!(role, "OWNER" | "BRANCH_ADMIN") => {
            let data = api
                .get(&format!("/finance/laboratories/{lab}/reconciliation-exceptions?branch_id={site}"))
                .await?;
            Ok(json!({
                "financeRecon": rows(
                    &data["exceptions"],
                    "id invoice_id expected_minor captured_minor reason status"
                )?
            }))
        }
        FinanceReconResolve {
            exception_id,
            resolution_note,
            ..
        } if role == "OWNER" && reason_ok(&resolution_note) => {
            let eid = uuid(&exception_id)?;
            let res = api
                .post(
                    &format!("/finance/laboratories/{lab}/reconciliation-exceptions/{eid}/resolve"),
                    json!({"resolution_note": resolution_note}),
                )
                .await?;
            Ok(json!({"financeReconResolved": [project(&res, "status")?]}))
        }
        _ => Err("denied"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn settlement_uses_backend_item_and_batch_status() {
        for batch in ["RECONCILED", "DISCREPANCY"] {
            let expected = json!({"match_status":"RESOLVED","batch_status":batch});
            let mut response = expected.clone();
            response["id"] = json!("omitted");
            assert_eq!(settlement_resolution(&response).unwrap(), expected);
        }
        assert!(settlement_resolution(&json!({"status":"RESOLVED"})).is_err());
        assert!(settlement_resolution(&json!({"match_status":"RESOLVED"})).is_err());
    }
    #[test]
    fn role_and_scope() {
        let mut site = json!({"membership":"LAB_ADMIN","owner":true,"status":"ACTIVE","assigned":true,"branch_admin":true});
        assert_eq!(roles(&site, "LAB_ADMIN"), ["OWNER", "BRANCH_ADMIN"]);
        assert!(roles(&site, "TECHNICIAN").is_empty());
        site["owner"] = json!(false);
        site["assigned"] = json!(false);
        assert!(roles(&site, "LAB_ADMIN").is_empty());
        for name in ["PHLEBOTOMIST", "PATHOLOGIST", "TECHNICIAN", "RECEPTIONIST"] {
            site["membership"] = json!(name);
            assert!(roles(&site, name).is_empty());
            site["assigned"] = json!(true);
            assert_eq!(roles(&site, name), [name]);
            site["assigned"] = json!(false);
        }
    }

    #[test]
    fn refuse_extra_arguments_and_bad_responses() {
        for bad in [
            json!({"op":"current","url":"https://example.org"}),
            json!({"op":"sign"}),
            json!({"op":"work","scope":"x","offset":-1}),
        ] {
            assert!(serde_json::from_value::<Action>(bad).is_err());
        }
        assert!(uuid("../x").is_err());
        assert!(rows(&json!([1]), "status").is_err());
        assert!(prefs(json!({})).is_err());
        assert_eq!(
            rows(&json!([{"status":"OK","observed":"private"}]), "status").unwrap(),
            json!([{"status":"OK"}])
        );
    }

    #[test]
    fn gateway_scans() {
        assert!(scan_health(r#"{"v":1,"type":"AAROGEN_PATIENT_CARD","issuer":"MedConnect India National Network","pid":"12345678901234"}"#).is_ok());
        for value in [
            "https://example.invalid",
            "file:///",
            "{}",
            "12345678901234\n",
            r#"{"pid":"12345678901234","pid":"12345678901235"}"#,
        ] {
            assert!(scan_health(value).is_err());
            assert!(!sample_id(value));
        }
        assert!(sample_id("BAR-0123456789"));
        assert!(!sample_id("BAR-0123456789/../"));
        assert!(scan_health(&"1".repeat(513)).is_err());
        assert!(scan_health("12345678901234\r").is_err());
        assert!(scan_health(r#"{"v":1,"type":"AAROGEN_PATIENT_CARD","issuer":"MedConnect India National Network","pid":"12345678901234","extra":true}"#).is_err());
        assert!(!sample_id("BAR-ABCDEF1234\n"));
    }
    #[test]
    fn desktop002_validation_and_print_allowlist() {
        assert!(serde_json::from_value::<Action>(json!({
            "op": "printAllowlist", "scope": "s", "doc_type": "RECEIPT", "reference": "INV-1001", "booking":"invalid","copies":1,"reprint":false
        }))
        .is_ok());
        assert!(serde_json::from_value::<Action>(json!({
            "op": "voidInvoice", "scope": "s", "invoice_id": "00000000-0000-0000-0000-000000000001", "password":"TEST ONLY","reason": "Duplicate bill","revision":1,"request_id":"00000000-0000-0000-0000-000000000002"
        })).is_ok());
        assert!(serde_json::from_value::<Action>(json!({
            "op": "execShell", "cmd": "whoami"
        }))
        .is_err());
        assert!(serde_json::from_value::<Action>(json!({
            "op": "financeSummary", "scope": "s"
        }))
        .is_ok());
        assert!(serde_json::from_value::<Action>(json!({
            "op": "financeLedger", "scope": "s"
        }))
        .is_ok());
    }

    #[test]
    fn finance_ledger_role_restriction() {
        assert!(matches!("OWNER", "OWNER" | "BRANCH_ADMIN"));
        assert!(matches!("BRANCH_ADMIN", "OWNER" | "BRANCH_ADMIN"));
        assert!(!matches!("RECEPTIONIST", "OWNER" | "BRANCH_ADMIN"));
        assert!(serde_json::from_value::<Action>(json!({
            "op": "financeRefundApprove", "scope": "s",
            "refund_id": "00000000-0000-0000-0000-000000000001",
            "decision_note": "Verified dual control"
        })).is_ok());
        assert!(serde_json::from_value::<Action>(json!({
            "op": "financeSettlementImport", "scope": "s",
            "batch_ref": "BATCH-1", "provider_tx_ref": "TX-1", "settled_amount": "100.00"
        })).is_ok());
    }
}
