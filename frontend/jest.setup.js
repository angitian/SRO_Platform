import "@testing-library/jest-dom";

// In-memory localStorage mock. Tests that need isolation can call
// localStorage.clear() in beforeEach. A real backing store (rather than
// jest.fn() returning undefined) is required so modules like the keyring
// that read/write localStorage at runtime can be exercised end-to-end.
const _store = new Map();
const localStorageMock = {
  getItem: (key) => (_store.has(key) ? _store.get(key) : null),
  setItem: (key, value) => {
    _store.set(key, String(value));
  },
  removeItem: (key) => {
    _store.delete(key);
  },
  clear: () => {
    _store.clear();
  },
  key: (i) => Array.from(_store.keys())[i] ?? null,
  get length() {
    return _store.size;
  },
};
global.localStorage = localStorageMock;

// Mock matchMedia
Object.defineProperty(window, "matchMedia", {
  writable: true,
  value: jest.fn().mockImplementation((query) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: jest.fn(),
    removeListener: jest.fn(),
    addEventListener: jest.fn(),
    removeEventListener: jest.fn(),
    dispatchEvent: jest.fn(),
  })),
});

// Mock IntersectionObserver
global.IntersectionObserver = class IntersectionObserver {
  constructor() {}
  disconnect() {}
  observe() {}
  takeRecords() {
    return [];
  }
  unobserve() {}
};

// Mock ResizeObserver
global.ResizeObserver = class ResizeObserver {
  constructor() {}
  disconnect() {}
  observe() {}
  unobserve() {}
};
