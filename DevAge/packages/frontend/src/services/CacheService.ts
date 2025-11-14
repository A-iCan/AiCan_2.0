export type CacheEntry<T> = { value: T; expires: number };

const DAY = 24 * 60 * 60 * 1000;

export const CacheService = {
  get<T>(key: string): T | null {
    try {
      const raw = localStorage.getItem(key);
      if (!raw) return null;
      const { value, expires } = JSON.parse(raw) as CacheEntry<T>;
      if (Date.now() > expires) {
        localStorage.removeItem(key);
        return null;
      }
      return value;
    } catch {
      return null;
    }
  },

  set<T>(key: string, value: T, ttlMs = DAY) {
    try {
      const entry: CacheEntry<T> = { value, expires: Date.now() + ttlMs };
      localStorage.setItem(key, JSON.stringify(entry));
    } catch (e) {
      console.error("Failed to write to cache", e);
    }
  }
};

