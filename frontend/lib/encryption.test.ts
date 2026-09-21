/**
 * Versioned ciphertext (`v1:`) both-order tolerance tests.
 *
 * Production currently has NO v1: rows (verified 2026-09-20 backup — student
 * fields use legacy {ct, nonce} JSON). These tests are the prevention guard:
 * whichever convention writes the NEXT v1: value, aesGcmDecrypt must read it
 * (GCM auth selects the correct field order).
 */
import { webcrypto } from "crypto";
import { TextDecoder as NodeTextDecoder, TextEncoder as NodeTextEncoder } from "util";

import { aesGcmDecrypt, ClientEncryption } from "@/lib/encryption";

// jest-environment-jsdom exposes only crypto.getRandomValues (no subtle) and
// no TextEncoder/TextDecoder — swap in Node's full webcrypto so the module
// under test (which uses global crypto.subtle) works end-to-end. jsdom
// defines `crypto` as a getter, so a plain assignment silently fails —
// defineProperty is required.
Object.defineProperty(globalThis, "crypto", {
  value: webcrypto,
  configurable: true,
  writable: true,
});
(globalThis as any).TextEncoder = NodeTextEncoder;
(globalThis as any).TextDecoder = NodeTextDecoder;

const subtle = webcrypto.subtle;

async function makeKey(): Promise<CryptoKey> {
  const raw = new Uint8Array(32);
  for (let i = 0; i < 32; i++) raw[i] = i;
  return subtle.importKey("raw", raw as unknown as ArrayBuffer, { name: "AES-GCM" }, false, [
    "encrypt",
    "decrypt",
  ]);
}

async function encryptBase64(
  plaintext: string,
  key: CryptoKey
): Promise<{ ct: string; nonce: string }> {
  const nonce = new Uint8Array(12);
  for (let i = 0; i < 12; i++) nonce[i] = 0xa0 + i;
  const data = new TextEncoder().encode(plaintext);
  const ct = new Uint8Array(await subtle.encrypt({ name: "AES-GCM", iv: nonce }, key, data));
  const b64 = (buf: Uint8Array) => Buffer.from(buf).toString("base64");
  return { ct: b64(ct), nonce: b64(nonce) };
}

describe("versioned ciphertext v1: both-order tolerance", () => {
  it("decrypts canonical order v1:{ciphertext}:{nonce}", async () => {
    const key = await makeKey();
    const { ct, nonce } = await encryptBase64("นักเรียน ก", key);
    expect(await aesGcmDecrypt(`v1:${ct}:${nonce}`, key)).toBe("นักเรียน ก");
  });

  it("decrypts legacy swapped order v1:{nonce}:{ciphertext}", async () => {
    const key = await makeKey();
    const { ct, nonce } = await encryptBase64("นักเรียน ข", key);
    expect(await aesGcmDecrypt(`v1:${nonce}:${ct}`, key)).toBe("นักเรียน ข");
  });

  it("decrypts legacy JSON {ct, nonce}", async () => {
    const key = await makeKey();
    const { ct, nonce } = await encryptBase64("นักเรียน ค", key);
    expect(await aesGcmDecrypt(JSON.stringify({ ct, nonce }), key)).toBe("นักเรียน ค");
  });

  it("decrypts ClientEncryption JSON {ciphertext, nonce}", async () => {
    const key = await makeKey();
    const client = new ClientEncryption();
    const rawKey = new Uint8Array(32);
    for (let i = 0; i < 32; i++) rawKey[i] = i;
    const encrypted = await client.encrypt("นักเรียน ง", rawKey);
    const cryptoKey = await subtle.importKey(
      "raw",
      rawKey as unknown as ArrayBuffer,
      { name: "AES-GCM" },
      false,
      ["encrypt", "decrypt"]
    );
    expect(
      await aesGcmDecrypt(JSON.stringify({ ciphertext: encrypted.ciphertext, nonce: encrypted.nonce }), cryptoKey)
    ).toBe("นักเรียน ง");
  });

  it("rejects a value that matches neither order", async () => {
    const key = await makeKey();
    await expect(aesGcmDecrypt("v1:AAAA:BBBB", key)).rejects.toThrow();
  });
});
