export interface EncryptedData {
  ciphertext: string;
  nonce: string;
}

export class ClientEncryption {
  private key: Uint8Array | null = null;
  private keyVersion: number | null = null;

  async generateKey(): Promise<Uint8Array> {
    return crypto.getRandomValues(new Uint8Array(32));
  }

  async importKey(base64Key: string): Promise<Uint8Array> {
    const binaryString = atob(base64Key);
    const bytes = new Uint8Array(binaryString.length);
    for (let i = 0; i < binaryString.length; i++) {
      bytes[i] = binaryString.charCodeAt(i);
    }
    this.key = bytes;
    return bytes;
  }

  exportKey(key: Uint8Array): string {
    return btoa(String.fromCharCode(...key));
  }

  async encrypt(plaintext: string, key: Uint8Array): Promise<EncryptedData> {
    const nonce = crypto.getRandomValues(new Uint8Array(12));
    const encoder = new TextEncoder();
    const data = encoder.encode(plaintext);
    
    const cryptoKey = await crypto.subtle.importKey(
      'raw',
      key.buffer as ArrayBuffer,
      { name: 'AES-GCM' },
      false,
      ['encrypt']
    );
    
    const encrypted = await crypto.subtle.encrypt(
      { name: 'AES-GCM', iv: nonce },
      cryptoKey,
      data.buffer as ArrayBuffer
    );
    
    return {
      ciphertext: btoa(String.fromCharCode(...new Uint8Array(encrypted))),
      nonce: btoa(String.fromCharCode(...nonce))
    };
  }

  async decrypt(encrypted: EncryptedData, key: Uint8Array): Promise<string> {
    const ciphertext = Uint8Array.from(atob(encrypted.ciphertext), c => c.charCodeAt(0));
    const nonce = Uint8Array.from(atob(encrypted.nonce), c => c.charCodeAt(0));
    
    const rawKeyBuffer = key.buffer.slice(key.byteOffset, key.byteOffset + key.byteLength);

    const cryptoKey = await crypto.subtle.importKey(
      'raw',
      rawKeyBuffer,
      { name: 'AES-GCM' },
      false,
      ['decrypt']
    );
    
    const decrypted = await crypto.subtle.decrypt(
      { name: 'AES-GCM', iv: nonce },
      cryptoKey,
      ciphertext
    );
    
    const decoder = new TextDecoder();
    return decoder.decode(decrypted);
  }

  async generateAnonymizedId(studentId: string, key: Uint8Array): Promise<string> {
    const encoder = new TextEncoder();
    const data = encoder.encode(studentId);
    
    const cryptoKey = await crypto.subtle.importKey(
      'raw',
      key.buffer as ArrayBuffer,
      { name: 'HMAC', hash: 'SHA-256' },
      false,
      ['sign']
    );
    
    const signature = await crypto.subtle.sign('HMAC', cryptoKey, data.buffer as ArrayBuffer);
    const hash = new Uint8Array(signature);
    const bytes = hash.slice(0, 10);
    return this.base32Encode(bytes);
  }

  private base32Encode(bytes: Uint8Array): string {
    const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
    let result = '';
    let bits = 0;
    let value = 0;
    
    for (const byte of bytes) {
      value = (value << 8) | byte;
      bits += 8;
      
      while (bits >= 5) {
        result += alphabet[(value >>> (bits - 5)) & 31];
        bits -= 5;
      }
    }
    
    if (bits > 0) {
      result += alphabet[(value << (5 - bits)) & 31];
    }
    
    return result;
  }

  setKey(key: Uint8Array, version: number) {
    this.key = key;
    this.keyVersion = version;
  }

  getKey(): { key: Uint8Array; version: number } | null {
    if (!this.key) return null;
    return { key: this.key, version: this.keyVersion! };
  }

  clearKey() {
    this.key = null;
    this.keyVersion = null;
  }
}

export const encryption = new ClientEncryption();
