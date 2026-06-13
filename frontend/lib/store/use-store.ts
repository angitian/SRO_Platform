import { create } from "zustand";
import { devtools, persist } from "zustand/middleware";

// Base store configuration
export const createStore = <T>(
  name: string,
  initialState: T
) => {
  return create<T>()(
    devtools(
      persist(
        (set, get) => ({
          ...initialState,
          setState: (partial: Partial<T>) => set(partial),
          getState: () => get(),
        }),
        {
          name: `sro-app-${name}`,
          partialize: (state) => {
            // Only persist specific keys
            const keysToPersist = Object.keys(initialState as object);
            const partial: any = {};
            keysToPersist.forEach((key) => {
              partial[key] = (state as any)[key];
            });
            return partial;
          },
        }
      ),
      { name: `SRO App ${name}` }
    )
  );
};

// Validation helper
export const validateState = <T>(
  state: T,
  schema: Record<keyof T, (value: any) => boolean>
): boolean => {
  for (const key in schema) {
    if (schema[key] && !schema[key]((state as any)[key])) {
      console.error(`Validation failed for ${key}`);
      return false;
    }
  }
  return true;
};

// Memoization helper
export const memoize = <T extends (...args: any[]) => any>(
  fn: T,
  getKey: (...args: Parameters<T>) => string
): T => {
  const cache = new Map<string, ReturnType<T>>();

  return ((...args: Parameters<T>) => {
    const key = getKey(...args);
    if (cache.has(key)) {
      return cache.get(key)!;
    }
    const result = fn(...args);
    cache.set(key, result);
    return result;
  }) as T;
};
