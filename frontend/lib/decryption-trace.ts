import { getAllMappings } from "@/lib/lookup-matrix";
import { keyring } from "@/lib/keyring";
import { extractCanonicalStudentHash } from "@/lib/token-utils";
import { ClientEncryption } from "@/lib/encryption";
import { unwrapEncryptedName } from "@/lib/decryption-helper";

export async function traceDecryptionFlow(
  rawToken: string,
  encryptedName?: string | null,
  keyVersion: number = 1,
  teacherId?: string
) {
  console.log(`[Trace Step 1: Input]`, rawToken);

  const canonicalHash = extractCanonicalStudentHash(rawToken);
  console.log(`[Trace Step 2: Canonical Hash]`, canonicalHash);

  let allMappings: any[] = [];
  try {
    allMappings = await getAllMappings();
  } catch (e) {
    console.error(`[Trace Step 3 Error]`, e);
  }
  const sampleTokens = allMappings.slice(0, 3).map((m: any) => m.compositeToken || m.masterToken || m.id);
  console.log(`[Trace Step 3: Lookup Matrix]`, `Size: ${allMappings.length}, Sample Tokens:`, sampleTokens);

  const matched = allMappings.find((m: any) => {
    const sid = m.compositeToken || m.masterToken || "";
    if (sid === rawToken) return true;
    const mHash = extractCanonicalStudentHash(sid);
    return mHash && canonicalHash && (mHash.startsWith(canonicalHash) || canonicalHash.startsWith(mHash));
  });

  if (matched) {
    console.log(`[Trace Step 4: Matching]`, matched);
  } else {
    console.log(`[Trace Step 4: Matching]`, "NO MATCH FOUND");
  }

  const tid = teacherId || "";
  const keyData = keyring.getKeyWithFallback(tid, keyVersion);
  const keyStatus = keyData?.key ? "Active" : (keyring.hasKeys(tid) ? "Invalid" : "Missing");
  console.log(`[Trace Step 5: Keyring]`, `Status: ${keyStatus}, Version: ${keyVersion}, TeacherId: ${tid}`);

  if (encryptedName && keyData?.key) {
    try {
      const unwrapped = unwrapEncryptedName(encryptedName);
      if (unwrapped) {
        const clientEncryption = new ClientEncryption();
        const rawKeyBytes = Uint8Array.from(atob(keyData.key), (c) => c.charCodeAt(0));
        const decryptedResult = await clientEncryption.decrypt(
          { ciphertext: unwrapped.ct, nonce: unwrapped.nonce },
          rawKeyBytes
        );
        console.log(`[Trace Step 6: Decryption]`, `SUCCESS: "${decryptedResult}"`);
      } else {
        console.log(`[Trace Step 6: Decryption]`, `FAILED: Invalid encrypted_name structure`);
      }
    } catch (err: any) {
      console.log(`[Trace Step 6: Decryption]`, `DECRYPTION ERROR: ${err?.message || err}`);
    }
  } else {
    console.log(`[Trace Step 6: Decryption]`, `FAILED: encrypted_name is ${encryptedName ? "present" : "missing"}, Key status: ${keyStatus}`);
  }
}
