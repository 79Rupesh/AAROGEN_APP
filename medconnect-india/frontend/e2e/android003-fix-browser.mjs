// Exercise the existing Vite QR and vault code in a real isolated Chromium origin.
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import { chromium } from "@playwright/test";

const vite = new URL("../../frontend-vite/", import.meta.url);
const requireVite = createRequire(new URL("package.json", vite));
const { build } = requireVite("esbuild");
const [mode, input, output] = process.argv.slice(2);
const data = JSON.parse(readFileSync(input, "utf8"));
assert.match(data.origin, /^http:\/\/127\.0\.0\.1:[0-9]+$/);
assert.equal(data.fixture, "TEST ONLY ANDROID-003-FIX");

const code = await build({
  stdin: {
    contents: [
      'import QRCode from "qrcode";',
      'import { validateQrPayload } from "./src/lib/qr/healthCardQr.ts";',
      'import { createPatientVault, exportVaultJson, importVaultJson,',
      '  selectVaultOwner, unlockPatientVault, lockVault } from "./src/lib/crypto/keystore.ts";',
      'globalThis.androidFixture = { QRCode, validateQrPayload, createPatientVault, exportVaultJson,',
      '  importVaultJson, selectVaultOwner, unlockPatientVault, lockVault };',
    ].join("\n"),
    resolveDir: fileURLToPath(vite),
  },
  bundle: true,
  platform: "browser",
  format: "iife",
  write: false,
});
const browser = await chromium.launch({ headless: true });
try {
  const page = await browser.newPage();
  await page.goto(data.origin + "/api/v1/health");
  await page.addScriptTag({ content: code.outputFiles[0].text });
  const result = await page.evaluate(async ({ mode, data }) => {
    const vault = globalThis.androidFixture;
    vault.selectVaultOwner("TEST ONLY closure");
    if (mode === "verify") {
      const parsed = vault.importVaultJson(data.envelope);
      const keys = Object.keys(JSON.parse(data.envelope)).sort().join(",");
      if (keys !== "ciphertext,created_at,iterations,iv,kdf,publicKey,salt,version") {
        throw new Error("Unexpected backup envelope fields");
      }
      const verified = await vault.unlockPatientVault(data.passphrase, parsed, {
        expectedPublicKey: data.publicKey,
      });
      try {
        return verified.publicKey.length === 32 && verified.privateKey.length === 32 &&
          parsed.publicKey === data.publicKey;
      } finally {
        verified.privateKey.fill(0);
        vault.lockVault();
      }
    }
    const normalized = vault.validateQrPayload(data.qr);
    if (!normalized.valid) throw new Error("Fixture QR not accepted by the existing web validator");
    const image = async (text) => (await vault.QRCode.toDataURL(text, {
      width: 360, margin: 4, errorCorrectionLevel: "M",
    })).split(",")[1];
    const webKey = await vault.createPatientVault(data.webPassphrase);
    try {
      return {
        valid: await image(normalized.serialized),
        malformed: await image("TEST ONLY invalid QR"),
        unsupported: await image(JSON.stringify({ ...normalized.payload, v: 2 })),
        badChecksum: await image(JSON.stringify({ ...normalized.payload, pid: data.invalidId })),
        blockedCard: await image(JSON.stringify({ ...normalized.payload, pid: data.blockedId })),
        webEnvelope: vault.exportVaultJson(webKey.envelope),
        webPublic: webKey.envelope.publicKey,
      };
    } finally {
      webKey.privateKey.fill(0);
      vault.lockVault();
    }
  }, { mode, data });
  if (mode === "verify") {
    assert.equal(result, true);
    console.log("Chromium opened the Android-exported encrypted backup.");
  } else {
    assert.equal(mode, "prepare");
    writeFileSync(output, JSON.stringify(result), { flag: "wx", mode: 0o600 });
  }
} finally {
  await browser.close();
}
