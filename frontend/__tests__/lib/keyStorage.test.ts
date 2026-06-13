import { describe, it, expect, beforeEach, afterEach } from 'vitest';
import { keyStorage } from '@/lib/keyStorage';

describe('KeyStorage', () => {
  beforeEach(() => {
    // Clear localStorage before each test
    if (typeof window !== 'undefined') {
      localStorage.clear();
    }
    keyStorage.clearAll();
  });

  afterEach(() => {
    // Clean up after each test
    if (typeof window !== 'undefined') {
      localStorage.clear();
    }
  });

  it('should store and retrieve teacher key', () => {
    const teacherId = 'teacher-123';
    const key = 'test-key-123';
    const keyVersion = 1;

    keyStorage.storeTeacherKey(teacherId, key, keyVersion);
    const stored = keyStorage.getTeacherKey(teacherId);

    expect(stored).toBeDefined();
    expect(stored?.key).toBe(key);
    expect(stored?.keyVersion).toBe(keyVersion);
  });

  it('should store and retrieve school key', () => {
    const schoolId = 'school-456';
    const key = 'test-school-key';
    const keyVersion = 2;

    keyStorage.storeSchoolKey(schoolId, key, keyVersion);
    const stored = keyStorage.getSchoolKey(schoolId);

    expect(stored).toBeDefined();
    expect(stored?.key).toBe(key);
    expect(stored?.keyVersion).toBe(keyVersion);
  });

  it('should remove teacher key', () => {
    const teacherId = 'teacher-789';
    keyStorage.storeTeacherKey(teacherId, 'key', 1);
    
    keyStorage.removeTeacherKey(teacherId);
    const stored = keyStorage.getTeacherKey(teacherId);

    expect(stored).toBeUndefined();
  });

  it('should remove school key', () => {
    const schoolId = 'school-012';
    keyStorage.storeSchoolKey(schoolId, 'key', 1);
    
    keyStorage.removeSchoolKey(schoolId);
    const stored = keyStorage.getSchoolKey(schoolId);

    expect(stored).toBeUndefined();
  });

  it('should clear all keys', () => {
    keyStorage.storeTeacherKey('teacher-1', 'key1', 1);
    keyStorage.storeSchoolKey('school-1', 'key2', 1);
    
    keyStorage.clearAll();
    
    expect(keyStorage.getTeacherKey('teacher-1')).toBeUndefined();
    expect(keyStorage.getSchoolKey('school-1')).toBeUndefined();
  });
});
