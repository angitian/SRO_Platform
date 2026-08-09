/**
 * Centralized Token Utilities for SRO Platform V2 Frontend
 */

/**
 * Extract clean upper-case hexadecimal student hash from any token, UUID, or anonymized_id string.
 * Examples:
 * - "STD-0cde1df3291159e-G5-C1-Y69-UNK" -> "0CDE1DF3291159E"
 * - "STD-STD-b8df-G5-Cป.2/1-Y2569" -> "B8DF"
 * - "STD-0a00-G5-Cป.2/1-Y2569" -> "0A00"
 * - "2396f44e-6543-4886-8083-9dce27bcaa42" -> "2396F44E"
 */
export function extractCanonicalStudentHash(token: string): string {
  if (!token) return "";
  const s = token.replace(/^(STD-V2-|STD-STD-|STD-)/i, "");
  const cleanStr = s.replace(/-/g, "");
  const match = cleanStr.match(/^([0-9a-fA-F]+)/);
  return match?.[1] ? match[1].toUpperCase() : "";
}

/**
 * Flexible prefix matching between two student tokens or hashes.
 * Returns true if one hash starts with the other or exact token match.
 */
export function matchStudentTokens(tokenA: string, tokenB: string): boolean {
  if (!tokenA || !tokenB) return false;
  if (tokenA === tokenB) return true;

  const hashA = extractCanonicalStudentHash(tokenA);
  const hashB = extractCanonicalStudentHash(tokenB);
  if (!hashA || !hashB) return false;
  const minLen = Math.min(hashA.length, hashB.length);
  if (minLen < 4) return hashA === hashB;
  return hashA.startsWith(hashB) || hashB.startsWith(hashA);
}

/**
 * Format clean student fallback label: นักเรียน (<HexHash>)
 * e.g., "STD-0a00-G5-Cป.2/1-Y2569" -> "นักเรียน (0A00)"
 */
export function formatStudentFallbackLabel(token: string): string {
  const hash = extractCanonicalStudentHash(token);
  if (hash) {
    const displayHash = hash.length > 8 ? hash.substring(0, 8) : hash;
    return `นักเรียน (${displayHash})`;
  }
  return token || "นักเรียน";
}
