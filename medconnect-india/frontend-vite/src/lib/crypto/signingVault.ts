import { ed25519 } from "@noble/curves/ed25519.js";
import { deriveVaultKey } from "./keystore";
import { base64ToUint8Array as decode, uint8ArrayToBase64 as encode, generateEd25519KeyPair, uint8ArrayToHex, signReportEd25519 } from "./reportCrypto";

interface Backup {
  format: "AAROGEN-ED25519-1";
  owner: string;
  lab: string;
  publicKey: string;
  salt: string;
  iv: string;
  encrypted: string;
}
const binding = (b: Backup) => new TextEncoder().encode(JSON.stringify([b.format,b.owner,b.lab,b.publicKey]));
const buffer = (a: Uint8Array) => a as unknown as BufferSource;

export async function createSigningBackup(owner: string, lab: string, password: string) {
  if (!owner || !lab || password.length<12) throw new Error("Use a signing passphrase of at least 12 characters.");
  const {privateKey, publicKeyHex}=generateEd25519KeyPair();
  try {
    const salt=crypto.getRandomValues(new Uint8Array(16)), iv=crypto.getRandomValues(new Uint8Array(12));
    const key=await deriveVaultKey(password,salt);
    const backup: Backup={format:"AAROGEN-ED25519-1",owner,lab,publicKey:publicKeyHex,salt:encode(salt),iv:encode(iv),encrypted:""};
    backup.encrypted=encode(new Uint8Array(await crypto.subtle.encrypt({name:"AES-GCM",iv,additionalData:binding(backup)},key,buffer(privateKey))));
    const enrollment={pathologist_user_id:owner,public_key_hex:publicKeyHex,
      proof_of_possession_b64:signReportEd25519(["enroll",owner,lab,publicKeyHex].join(":"),privateKey)};
    return {backup:JSON.stringify(backup), enrollment};
  } finally {privateKey.fill(0);}
}

export async function unlockSigningBackup(raw:string, owner:string, lab:string, password:string, enrolled:string) {
  if(raw.length>2048) throw new Error("Invalid signing backup.");
  const b=JSON.parse(raw) as Backup;
  if(b.format!=="AAROGEN-ED25519-1" || b.owner!==owner || b.lab!==lab || !/^[0-9a-f]{64}$/.test(enrolled) || b.publicKey!==enrolled)
    throw new Error("Backup does not match the active laboratory signing key.");
  const salt=decode(b.salt),iv=decode(b.iv),cipher=decode(b.encrypted);
  if(salt.length!==16 || iv.length!==12 || cipher.length!==48) throw new Error("Invalid signing backup.");
  const key=await deriveVaultKey(password,salt);
  const secret=new Uint8Array(await crypto.subtle.decrypt({name:"AES-GCM",iv:buffer(iv),additionalData:binding(b)},key,buffer(cipher)));
  if(uint8ArrayToHex(ed25519.getPublicKey(secret))!==enrolled) {secret.fill(0);throw new Error("Signing key ownership mismatch.");}
  return secret;
}

