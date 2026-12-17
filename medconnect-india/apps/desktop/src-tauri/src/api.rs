use crate::{field, id, security::Vault, Result};
use reqwest::{Client, Method};
use serde_json::{json, Value};
use std::time::{Duration, Instant};
use zeroize::Zeroizing;

pub struct Api {
    http: Client,
    base: String,
    access: Zeroizing<String>,
    refresh: Option<Vault>,
    rotate_at: Instant,
    pub account: String,
}

fn origin(port: &str) -> Result<String> {
    let number = port.parse::<u16>().map_err(|_| "offline")?;
    if !cfg!(debug_assertions) || number < 1024 || number.to_string() != port {
        return Err("offline");
    }
    Ok(format!("http://127.0.0.1:{number}/api/v1"))
}

const STAGING: &str = "https://127.0.0.1:18443/api/v1";

fn connection(
    mode: Option<&str>,
    port: Option<&str>,
    ca: Option<&str>,
) -> Result<(String, Client)> {
    let mut builder = Client::builder()
        .no_proxy()
        .redirect(reqwest::redirect::Policy::none())
        .timeout(Duration::from_secs(12))
        .connect_timeout(Duration::from_secs(4));
    let base = match (mode, port, ca) {
        (None, Some(p), None) => origin(p)?,
        (Some("TEST_ONLY_HTTPS"), None, Some(pem))
            if cfg!(debug_assertions) && pem.len() <= 8192 =>
        {
            let root = reqwest::Certificate::from_pem(pem.as_bytes()).map_err(|_| "offline")?;
            builder = builder
                .https_only(true)
                .tls_built_in_root_certs(false)
                .add_root_certificate(root);
            STAGING.to_owned()
        }
        _ => return Err("offline"),
    };
    Ok((base, builder.build().map_err(|_| "offline")?))
}

impl Api {
    pub fn new() -> Result<Self> {
        let (base, http) = connection(
            std::env::var("AAROGEN_DESKTOP_MODE").ok().as_deref(),
            std::env::var("AAROGEN_TEST_PORT").ok().as_deref(),
            std::env::var("AAROGEN_TEST_ROOT_PEM").ok().as_deref(),
        )?;
        Ok(Self {
            http,
            base,
            access: Zeroizing::default(),
            refresh: None,
            rotate_at: Instant::now(),
            account: String::new(),
        })
    }

    async fn send(
        &self,
        method: Method,
        path: &str,
        payload: Option<&Value>,
        auth: bool,
    ) -> Result<Value> {
        if !path.starts_with('/') || path.contains("..") || path.contains("//") {
            return Err("denied");
        }
        let mut req = self.http.request(method, format!("{}{path}", self.base));
        if auth {
            req = req.bearer_auth(self.access.as_str());
        }
        if let Some(data) = payload {
            req = req.json(data);
        }
        let mut res = req.send().await.map_err(|_| "offline")?;
        match res.status().as_u16() {
            204 => return Ok(Value::Null),
            200..=299 => (),
            401 => return Err("session"),
            403 | 404 => return Err("denied"),
            400 | 409 | 422 => return Err("input"),
            429 => return Err("limit"),
            _ => return Err("offline"),
        }
        let mut buf = Zeroizing::new(Vec::new());
        while let Some(chunk) = res.chunk().await.map_err(|_| "offline")? {
            if buf.len() + chunk.len() > 1_048_576 {
                return Err("invalid");
            }
            buf.extend_from_slice(&chunk);
        }
        serde_json::from_slice(&buf).map_err(|_| "invalid")
    }

    pub async fn recovery(&self, confirm: bool, body: Value) -> Result<Value> {
        self.send(
            Method::POST,
            if confirm {
                "/auth/password-reset/confirm"
            } else {
                "/auth/password-reset/request"
            },
            Some(&body),
            false,
        )
        .await?;
        Ok(json!({"done":true}))
    }

    pub async fn login(&mut self, email: String, password: String) -> Result<()> {
        let reply = self
            .send(
                Method::POST,
                "/auth/login",
                Some(&json!({"email":email,"password":password})),
                false,
            )
            .await?;
        self.access = Zeroizing::new(field(&reply, "access_token")?.to_owned());
        self.account = id(&self.send(Method::GET, "/auth/me", None, true).await?, "id")?;
        self.credentials(reply)
    }

    fn credentials(&mut self, data: Value) -> Result<()> {
        let seconds = data["expires_in_seconds"]
            .as_u64()
            .filter(|s| *s > 0 && *s <= 86400)
            .ok_or("invalid")?;
        self.access = Zeroizing::new(field(&data, "access_token")?.to_owned());
        self.refresh = Some(Vault::protect(
            &self.account,
            field(&data, "refresh_token")?,
        )?);
        self.rotate_at = Instant::now() + Duration::from_secs(seconds.saturating_sub(30));
        Ok(())
    }

    pub async fn rotate(&mut self) -> Result<()> {
        let token = self
            .refresh
            .take()
            .ok_or("session")?
            .reveal(&self.account)?;
        let data = self
            .send(
                Method::POST,
                "/auth/refresh",
                Some(&json!({"refresh_token":token.as_str()})),
                false,
            )
            .await?;
        self.credentials(data)?;
        let me = self.send(Method::GET, "/auth/me", None, true).await?;
        if id(&me, "id")? != self.account || me["is_active"] != true {
            return Err("session");
        }
        Ok(())
    }

    // The native session mutex serializes token rotation and protected calls.
    // Only reads can be repeated, once, on an expired access token.
    async fn call(&mut self, method: Method, path: &str, body: Option<Value>) -> Result<Value> {
        let rotated = Instant::now() >= self.rotate_at;
        if rotated {
            self.rotate().await?;
        }
        match self.send(method.clone(), path, body.as_ref(), true).await {
            Err("session") if !rotated && method == Method::GET => {
                self.rotate().await?;
                self.send(method, path, None, true).await
            }
            result => result,
        }
    }
    pub async fn get(&mut self, path: &str) -> Result<Value> {
        self.call(Method::GET, path, None).await
    }
    pub async fn post(&mut self, path: &str, data: Value) -> Result<Value> {
        self.call(Method::POST, path, Some(data)).await
    }
    pub async fn save(&mut self, data: Value) -> Result<Value> {
        self.call(Method::PUT, "/lab-booking/mobile/preferences", Some(data))
            .await
    }
    pub async fn revoke(&mut self) -> Result<()> {
        self.call(Method::POST, "/auth/logout", None)
            .await
            .map(|_| ())
    }
}

#[test]
fn fixed_test_origin() {
    for bad in [
        "80",
        "0",
        "https://untrusted",
        "5000/",
        "3000@host",
        "65536",
        "",
    ] {
        assert!(origin(bad).is_err());
    }
    assert_eq!(origin("8123").unwrap(), "http://127.0.0.1:8123/api/v1")
}

#[test]
fn staging_never_falls_back() {
    assert!(connection(Some("TEST_ONLY_HTTPS"), Some("8123"), None).is_err());
    assert!(connection(Some("TEST_ONLY_HTTPS"), None, None).is_err());
    assert!(connection(Some("https://example.invalid"), None, None).is_err());
    assert!(connection(None, Some("8123"), Some("bad")).is_err());
    assert_eq!(STAGING, "https://127.0.0.1:18443/api/v1");
}
