// Smart Mapping Logic for Device Switching (Level 2 Recovery)
// Cross-references locally generated tokens with cloud data

import { StudentMapping, getMappingsByClassroom } from './lookup-matrix';

export interface MappingResult {
  matched: MatchedStudent[];
  newInLocal: UnmatchedStudent[];
  missingInLocal: MissingStudent[];
}

export interface MatchedStudent {
  compositeToken: string;
  realName: string;
  cloudData: CloudPerformanceData;
}

export interface UnmatchedStudent {
  compositeToken: string;
  realName: string;
  status: 'pending_first_score';
}

export interface MissingStudent {
  compositeToken: string;
  cloudData: CloudPerformanceData;
  suggestedMatch?: string;
}

export interface CloudPerformanceData {
  avgScore: number;
  avgPercentage: number;
  count: number;
  gradeLevel: number;
  subjectCode: string;
}

/**
 * Perform smart mapping between local file and cloud data
 */
export async function performSmartMapping(
  localMappings: StudentMapping[],
  cloudTokens: string[],
  cloudData: Map<string, CloudPerformanceData>
): Promise<MappingResult> {
  const localTokenSet = new Set(localMappings.map(m => m.compositeToken));
  const cloudTokenSet = new Set(cloudTokens);
  
  const matched: MatchedStudent[] = [];
  const newInLocal: UnmatchedStudent[] = [];
  const missingInLocal: MissingStudent[] = [];
  
  // Find matches
  for (const mapping of localMappings) {
    if (cloudTokenSet.has(mapping.compositeToken)) {
      matched.push({
        compositeToken: mapping.compositeToken,
        realName: mapping.realName,
        cloudData: cloudData.get(mapping.compositeToken)!
      });
    } else {
      newInLocal.push({
        compositeToken: mapping.compositeToken,
        realName: mapping.realName,
        status: 'pending_first_score'
      });
    }
  }
  
  // Find missing in local (have cloud scores but no local name mapping)
  for (const cloudToken of cloudTokens) {
    if (!localTokenSet.has(cloudToken)) {
      missingInLocal.push({
        compositeToken: cloudToken,
        cloudData: cloudData.get(cloudToken)!
      });
    }
  }
  
  return { matched, newInLocal, missingInLocal };
}

/**
 * Suggest name matches for missing students based on phonetic similarity
 */
export function suggestMatches(
  missingStudents: MissingStudent[],
  localMappings: StudentMapping[]
): MissingStudent[] {
  return missingStudents.map(missing => {
    // Simple suggestion: find mapping with same master token prefix
    const masterPrefix = missing.compositeToken.split('-').slice(0, 2).join('-');
    const suggestion = localMappings.find(m => 
      m.compositeToken.startsWith(masterPrefix) && 
      m.compositeToken !== missing.compositeToken
    );
    
    return {
      ...missing,
      suggestedMatch: suggestion?.realName
    };
  });
}
