// Local Lookup Matrix using IndexedDB (Dexie)
// Stores composite_token <-> real_name mappings locally on teacher's device only

import Dexie, { Table } from 'dexie';
import { extractCanonicalStudentHash } from '@/lib/token-utils';

export interface StudentMapping {
  compositeToken: string;
  realName: string;
  masterToken: string;
  gradeLevel: number;
  classroom: string;
  academicYear: string;
  subjectCode: string;
  timestamp: number;
}

class LookupMatrixDB extends Dexie {
  mappings!: Table<StudentMapping>;

  constructor() {
    super('SRO_LookupMatrix');
    this.version(1).stores({
      mappings: 'compositeToken, masterToken, classroom, academicYear, subjectCode'
    });
  }
}

const db = new LookupMatrixDB();

export async function saveMapping(mapping: StudentMapping): Promise<void> {
  await db.mappings.put(mapping);
}

export async function saveMappings(mappings: StudentMapping[]): Promise<void> {
  await db.mappings.bulkPut(mappings);
}

export async function getMapping(compositeToken: string): Promise<StudentMapping | undefined> {
  const exact = await db.mappings.get(compositeToken);
  if (exact) return exact;

  const hash = extractCanonicalStudentHash(compositeToken);
  if (!hash || hash.length < 4) return undefined;

  const all = await db.mappings.toArray();
  return all.find((m) => {
    const mHash = extractCanonicalStudentHash(m.compositeToken);
    return mHash && (mHash.startsWith(hash) || hash.startsWith(mHash));
  });
}

export async function getMappingsByClassroom(
  classroom: string,
  academicYear: string
): Promise<StudentMapping[]> {
  return await db.mappings
    .where('classroom')
    .equals(classroom)
    .and(m => m.academicYear === academicYear)
    .toArray();
}

export async function getMappingsByMasterToken(masterToken: string): Promise<StudentMapping[]> {
  return await db.mappings
    .where('masterToken')
    .equals(masterToken)
    .toArray();
}

export async function getAllMappings(): Promise<StudentMapping[]> {
  return await db.mappings.toArray();
}

export async function deleteMapping(compositeToken: string): Promise<void> {
  await db.mappings.delete(compositeToken);
}

export async function clearMappings(): Promise<void> {
  await db.mappings.clear();
}

export async function hasMappings(): Promise<boolean> {
  const count = await db.mappings.count();
  return count > 0;
}

export async function getMappingsCount(): Promise<number> {
  return await db.mappings.count();
}

function normalizeThaiName(name: string): string {
  return name
    .trim()
    .replace(/\s+/g, " ")
    .replace(/^(ด\.ช\.|ด\.ญ\.|นาย|นางสาว|นาง)\s*/, "")
    .trim();
}

/**
 * Find a mapping by exact or partial real name match.
 * Tries exact match first, then normalized partial match.
 */
export async function findMappingByName(name: string): Promise<StudentMapping | undefined> {
  const all = await db.mappings.toArray();
  const input = normalizeThaiName(name);

  // 1. Exact match on realName
  const exact = all.find(m => m.realName.trim() === name.trim());
  if (exact) return exact;

  // 2. Normalized exact match
  const normExact = all.find(m => normalizeThaiName(m.realName) === input);
  if (normExact) return normExact;

  // 3. Partial match (first name or last name)
  const parts = input.split(" ");
  if (parts.length >= 2) {
    const firstName = parts[0] as string;
    const lastName = parts[parts.length - 1] as string;
    if (!firstName || !lastName) return undefined;
    const partial = all.find(
      m => {
        const mNorm = normalizeThaiName(m.realName);
        return mNorm.includes(firstName) && mNorm.includes(lastName);
      }
    );
    if (partial) return partial;
  }

  return undefined;
}
