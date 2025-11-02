/**
 * Node.js polyfills for browser globals
 * Fixes "self is not defined" errors during server-side rendering
 */

// Only run polyfills in Node.js/server environment
if (typeof window === 'undefined' && typeof globalThis !== 'undefined') {
  // Polyfill for 'self' in Node.js environment using globalThis
  if (typeof globalThis.self === 'undefined') {
    Object.defineProperty(globalThis, 'self', {
      value: globalThis,
      writable: true,
      configurable: true
    });
  }
  
  if (typeof globalThis.window === 'undefined') {
    Object.defineProperty(globalThis, 'window', {
      value: globalThis,
      writable: true,
      configurable: true
    });
  }
  
  if (typeof globalThis.document === 'undefined') {
    Object.defineProperty(globalThis, 'document', {
      value: {},
      writable: true,
      configurable: true
    });
  }
}

// Legacy global support for older Node.js
if (typeof window === 'undefined' && typeof global !== 'undefined') {
  if (typeof (global as any).self === 'undefined') {
    Object.defineProperty(global, 'self', {
      value: global,
      writable: true,
      configurable: true
    });
  }
  
  if (typeof (global as any).window === 'undefined') {
    Object.defineProperty(global, 'window', {
      value: global,
      writable: true,
      configurable: true
    });
  }
  
  if (typeof (global as any).document === 'undefined') {
    Object.defineProperty(global, 'document', {
      value: {},
      writable: true,
      configurable: true
    });
  }
}

export {};