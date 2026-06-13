// Deterministic Token Generator for Student Identity Decoupling (V2.8)
// SHA-256 based hashing with Platform Master Salt

import SHA256 from 'crypto-js/sha256';

const PLATFORM_MASTER_SALT = process.env.NEXT_PUBLIC_PLATFORM_MASTER_SALT || 'default-salt-change-in-production';

/**
 * Generate master token from raw student ID and national ID
 * Format: STD-<12-char-hash>
 */
export function generateMasterToken(
  studentId: string,
  nationalId: string
): string {
  if (!PLATFORM_MASTER_SALT) {
    throw new Error('PLATFORM_MASTER_SALT is not configured');
  }
  
  const input = `${studentId.trim()}${nationalId.trim()}${PLATFORM_MASTER_SALT}`;
  const hash = SHA256(input).toString();
  return `STD-${hash.substring(0, 12)}`;
}

/**
 * Generate master token V2 with school-specific salt
 * Incorporates school_id (10-digit SMIS) into the hash for school-scoped uniqueness
 * Format: STD-<12-char-hash>
 * NOTE: V2 produces DIFFERENT tokens than V1 for the same student — do not mix in same dataset
 */
export function generateMasterTokenV2(
  studentId: string,
  nationalId: string,
  schoolId: string
): string {
  if (!PLATFORM_MASTER_SALT) {
    throw new Error('PLATFORM_MASTER_SALT is not configured');
  }

  const input = `${studentId.trim()}${nationalId.trim()}${schoolId.trim()}${PLATFORM_MASTER_SALT}`;
  const hash = SHA256(input).toString();
  return `STD-V2-${hash.substring(0, 12).toUpperCase()}`;
}

/**
 * Generate composite token by appending metadata to master token
 * Format: STD-999-G<grade>-C<classroom>-Y<year>-<subject>
 */
export function generateCompositeToken(
  masterToken: string,
  gradeLevel: number,
  classroom: string,
  academicYear: string,
  subjectCode: string
): string {
  // Normalize inputs
  const normalizedClassroom = classroom.replace(/\//g, '').replace(/\s/g, '');
  const normalizedYear = academicYear.replace(/^25/, ''); // 2569 -> 69
  
  return `${masterToken}-G${gradeLevel}-C${normalizedClassroom}-Y${normalizedYear}-${subjectCode.toUpperCase()}`;
}

/**
 * Parse composite token into components
 */
export function parseCompositeToken(compositeToken: string): {
  masterToken: string;
  gradeLevel: number;
  classroom: string;
  academicYear: string;
  subjectCode: string;
} {
  const parts = compositeToken.split('-');

  // V2 format: STD-V2-<hash>-G<grade>-C<class>-Y<year>-<subject> (7 parts)
  // V1 format: STD-<hash>-G<grade>-C<class>-Y<year>-<subject> (6 parts)
  const isV2 = parts.length >= 7 && parts[1] === 'V2';
  const minParts = isV2 ? 7 : 6;

  if (parts.length < minParts) {
    throw new Error('Invalid composite token format');
  }

  const gradeIndex = isV2 ? 3 : 2;
  const classIndex = isV2 ? 4 : 3;
  const yearIndex = isV2 ? 5 : 4;
  const subjectIndex = isV2 ? 6 : 5;

  const gradeStr = parts[gradeIndex]?.replace('G', '');
  const classroomStr = parts[classIndex]?.replace('C', '');
  const yearStr = parts[yearIndex]?.replace('Y', '');
  const subjectStr = parts[subjectIndex];

  if (!gradeStr || !classroomStr || !yearStr || !subjectStr) {
    throw new Error('Invalid composite token format');
  }

  // V2 master token includes the V2 part + hash; V1 master token is STD-hash
  const masterToken = isV2
    ? `${parts[0]}-${parts[1]}-${parts[2]}`
    : `${parts[0]}-${parts[1]}`;

  return {
    masterToken,
    gradeLevel: parseInt(gradeStr, 10),
    classroom: classroomStr,
    academicYear: `25${yearStr}`,
    subjectCode: subjectStr
  };
}

/**
 * Extract master token prefix from composite token for longitudinal queries
 */
export function extractMasterTokenPrefix(compositeToken: string): string {
  const parts = compositeToken.split('-');
  if (parts.length < 2) {
    throw new Error('Invalid composite token format');
  }
  // V2 format: STD-V2-<hash>-G<grade>-... (7+ parts, parts[1] === 'V2')
  // V1 format: STD-<hash>-G<grade>-... (6+ parts)
  if (parts.length >= 3 && parts[1] === 'V2') {
    return `${parts[0]}-${parts[1]}-${parts[2]}`;
  }
  return `${parts[0]}-${parts[1]}`;
}
