mod api;
mod commands;
mod security;

use api::Api;
use commands::Action;
use serde_json::{json, Value};
use std::time::{Duration, Instant};
use tauri::{State, WebviewUrl, WebviewWindowBuilder};
use tokio::sync::{watch, Mutex};

type Result<T> = std::result::Result<T, &'static str>;
fn field<'a>(value: &'a Value, key: &str) -> Result<&'a str> {
    value[key]
        .as_str()
        .filter(|s| !s.is_empty() && s.len() <= 16384)
        .ok_or("invalid")
}
fn id(value: &Value, key: &str) -> Result<String> {
    uuid::Uuid::parse_str(field(value, key)?)
        .map(|v| v.to_string())
        .map_err(|_| "invalid")
}

struct Active {
    api: Api,
    touched: Instant,
}
struct Desk {
    session: Mutex<Option<Active>>,
    epoch: watch::Sender<u64>,
}

async fn process(session: &mut Option<Active>, action: Action) -> Result<Value> {
    match action {
        Action::Login { email, password }
            if session.is_none()
                && email.len() <= 254
                && email.contains('@')
                && (1..=256).contains(&password.len()) =>
        {
            let mut api = Api::new()?;
            api.login(email, password).await?;
            *session = Some(Active {
                api,
                touched: Instant::now(),
            });
            let data = commands::execute(
                &mut session.as_mut().ok_or("session")?.api,
                Action::Current {},
            )
            .await?;
            Ok(data)
        }
        Action::Recovery { email }
            if session.is_none() && email.len() <= 254 && email.contains('@') =>
        {
            Api::new()?.recovery(false, json!({"email":email})).await
        }
        Action::Reset { token, password }
            if session.is_none()
                && (1..=256).contains(&token.len())
                && (8..=128).contains(&password.len()) =>
        {
            Api::new()?
                .recovery(true, json!({"token":token,"new_password":password}))
                .await
        }
        Action::Login { .. } | Action::Recovery { .. } | Action::Reset { .. } => Err("input"),
        other => {
            let active = session.as_mut().ok_or("session")?;
            if active.touched.elapsed() >= Duration::from_secs(300) {
                return Err("session");
            }
            if !matches!(&other, Action::Check { .. }) {
                active.touched = Instant::now();
            }
            commands::execute(&mut active.api, other).await
        }
    }
}

async fn clear(session: &mut Option<Active>) -> Result<()> {
    if let Some(mut active) = session.take() {
        tokio::time::timeout(Duration::from_secs(5), active.api.revoke())
            .await
            .map_err(|_| "offline")?
            .map_err(|_| "offline")?;
    }
    Ok(())
}

#[tauri::command]
async fn lock(state: State<'_, Desk>) -> Result<()> {
    state.epoch.send_modify(|n| *n = n.wrapping_add(1));
    let mut session = state.session.lock().await;
    clear(&mut session).await
}

#[tauri::command]
async fn dispatch(state: State<'_, Desk>, action: Action) -> Result<Value> {
    let mut signal = state.epoch.subscribe();
    let mut session = state.session.try_lock().map_err(|_| "busy")?;
    let result = tokio::select! {
        biased;
        _=signal.changed()=>return Err("session"),
        result=tokio::time::timeout(Duration::from_secs(35),process(&mut session,action))=>result.unwrap_or(Err("offline"))
    };
    if matches!(result, Err("denied" | "session" | "invalid" | "offline")) {
        let _ = clear(&mut session).await;
    }
    result
}

fn local(url: &tauri::Url) -> bool {
    url.origin().ascii_serialization() == "http://tauri.localhost"
        && matches!(url.path(), "/" | "/index.html")
        && url.query().is_none()
        && url.username().is_empty()
        && url.password().is_none()
}

pub fn run() {
    tauri::Builder::default()
        .manage(Desk {
            session: Mutex::new(None),
            epoch: watch::channel(0).0,
        })
        .invoke_handler(tauri::generate_handler![dispatch, lock])
        .setup(|app| {
            WebviewWindowBuilder::new(app, "main", WebviewUrl::default())
                .title("AAROGEN • Laboratory • TEST ONLY")
                .inner_size(1190., 790.)
                .min_inner_size(720., 520.)
                .incognito(true)
                .devtools(false)
                .disable_drag_drop_handler()
                .on_navigation(local)
                .on_new_window(|_, _| tauri::webview::NewWindowResponse::Deny)
                .on_download(|_, _| false)
                .build()?;
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("desktop startup failed");
}

#[test]
fn local_document_only() {
    assert!(local(
        &tauri::Url::parse("http://tauri.localhost/").unwrap()
    ));
    for bad in [
        "https://example.org/",
        "http://tauri.localhost.evil/",
        "http://tauri.localhost/private",
        "file:///data",
        "http://tauri.localhost/?redirect=1",
    ] {
        assert!(!local(&tauri::Url::parse(bad).unwrap()));
    }
}
