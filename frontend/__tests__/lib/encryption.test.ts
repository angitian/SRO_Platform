import { describe, it, expect } from 'vitest';
import { encryption } from '@/lib/encryption';

describe('ClientEncryption', () => {
  it('should generate a key', async () => {
    const key = await encryption.generateKey();
    expect(key).toHaveLength(32);
  });

  it('should encrypt and decrypt correctly', async () => {
    const key = await encryption.generateKey();
    const plaintext = 'Test Student Name';
    
    const encrypted = await encryption.encrypt(plaintext, key);
    const decrypted = await encryption.decrypt(encrypted, key);
    
    expect(decrypted).toBe(plaintext);
  });

  it('should generate deterministic anonymized ID', async () => {
    const key = await encryption.generateKey();
    const studentId = 'STD001';
    
    const id1 = await encryption.generateAnonymizedId(studentId, key);
    const id2 = await encryption.generateAnonymizedId(studentId, key);
    
    expect(id1).toBe(id2);
  });
});
