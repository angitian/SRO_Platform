// Data Asymmetry Detector
// Checks if IndexedDB is empty but cloud has data (device switch/cache clear)

import { getMappingsByClassroom, hasMappings } from './lookup-matrix';

export interface AsymmetryResult {
  hasAsymmetry: boolean;
  localCount: number;
  cloudCount: number;
  classroom: string;
  academicYear: string;
}

/**
 * Detect data asymmetry between local IndexedDB and cloud
 */
export async function detectDataAsymmetry(
  classroom: string,
  academicYear: string,
  fetchCloudCount: () => Promise<number>
): Promise<AsymmetryResult> {
  // Check local IndexedDB count
  const localMappings = await getMappingsByClassroom(classroom, academicYear);
  const localCount = localMappings.length;
  
  // Fetch cloud count via API
  const cloudCount = await fetchCloudCount();
  
  // Asymmetry: cloud has data but local is empty
  const hasAsymmetry = cloudCount > 0 && localCount === 0;
  
  return {
    hasAsymmetry,
    localCount,
    cloudCount,
    classroom,
    academicYear
  };
}

/**
 * Check if any mappings exist at all (for first-time user detection)
 */
export async function hasAnyLocalData(): Promise<boolean> {
  return await hasMappings();
}
