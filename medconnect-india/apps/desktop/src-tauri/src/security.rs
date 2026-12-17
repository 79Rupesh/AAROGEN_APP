//! Refresh secrets live only in a Windows-user DPAPI blob, scoped to this login.
use crate::Result;
use ring::{
    hmac,
    rand::{SecureRandom, SystemRandom},
};
use windows_sys::Win32::{
    Foundation::LocalFree,
    Security::Cryptography::{
        CryptProtectData, CryptUnprotectData, CRYPTPROTECT_UI_FORBIDDEN, CRYPT_INTEGER_BLOB,
    },
};
use zeroize::{Zeroize, Zeroizing};

// Some DPAPI header changes are ignored by Windows. Authenticate all bytes
// before invoking the OS decoder. Each rotation gets a fresh in-memory key.
pub struct Vault(Zeroizing<Vec<u8>>, Zeroizing<[u8; 32]>, hmac::Tag);

impl Vault {
    pub fn protect(account: &str, secret: &str) -> Result<Self> {
        if !(16..=4096).contains(&secret.len()) {
            return Err("session");
        }
        let ciphertext = transform(secret.as_bytes(), account, true)?;
        let mut key = Zeroizing::new([0u8; 32]);
        SystemRandom::new()
            .fill(key.as_mut())
            .map_err(|_| "session")?;
        let tag = hmac::sign(
            &hmac::Key::new(hmac::HMAC_SHA256, key.as_ref()),
            &ciphertext,
        );
        Ok(Self(ciphertext, key, tag))
    }

    pub fn reveal(&self, account: &str) -> Result<Zeroizing<String>> {
        hmac::verify(
            &hmac::Key::new(hmac::HMAC_SHA256, self.1.as_ref()),
            &self.0,
            self.2.as_ref(),
        )
        .map_err(|_| "session")?;
        let bytes = transform(&self.0, account, false)?;
        std::str::from_utf8(&bytes)
            .map(|s| Zeroizing::new(s.to_owned()))
            .map_err(|_| "session")
    }
}

fn transform(bytes: &[u8], account: &str, seal: bool) -> Result<Zeroizing<Vec<u8>>> {
    fn blob(bytes: &[u8]) -> CRYPT_INTEGER_BLOB {
        CRYPT_INTEGER_BLOB {
            cbData: bytes.len() as u32,
            pbData: bytes.as_ptr().cast_mut(),
        }
    }
    let entropy = format!("in.aarogen.desktop.test/{account}");
    let mut out = CRYPT_INTEGER_BLOB::default();
    let null = std::ptr::null();
    // DPAPI borrows the input and entropy for this call only. Its output
    // must be wiped while still owned by us, then freed using LocalFree.
    unsafe {
        let ok = if seal {
            CryptProtectData(
                &blob(bytes),
                null,
                &blob(entropy.as_bytes()),
                null.cast(),
                null.cast(),
                CRYPTPROTECT_UI_FORBIDDEN,
                &mut out,
            )
        } else {
            CryptUnprotectData(
                &blob(bytes),
                std::ptr::null_mut(),
                &blob(entropy.as_bytes()),
                null.cast(),
                null.cast(),
                CRYPTPROTECT_UI_FORBIDDEN,
                &mut out,
            )
        };
        if ok == 0 || out.pbData.is_null() {
            return Err("session");
        }
        let bytes = std::slice::from_raw_parts_mut(out.pbData, out.cbData as usize);
        let result = Zeroizing::new(bytes.to_vec());
        bytes.zeroize();
        LocalFree(out.pbData.cast());
        Ok(result)
    }
}

#[test]
fn scoped_dpapi_roundtrip_and_tampering() {
    let sample = "TEST ONLY synthetic refresh";
    let mut vault = Vault::protect("one", sample).unwrap();
    assert!(!vault
        .0
        .windows(sample.len())
        .any(|s| s == sample.as_bytes()));
    assert_eq!(vault.reveal("one").unwrap().as_str(), sample);
    assert!(vault.reveal("two").is_err());
    for index in 0..vault.0.len() {
        vault.0[index] ^= 1;
        assert!(vault.reveal("one").is_err());
        vault.0[index] ^= 1;
    }
}
