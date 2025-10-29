/**
 * Data URI utilities for audio and image normalization
 * Ensures raw base64 becomes playable/displayable with correct MIME types
 * 
 * Per CG's surgical fix for audio rendering
 */

/**
 * Ensure audio data has proper data URI format with MIME type
 * Handles:
 * - Raw base64 → data:audio/mpeg;base64,...
 * - Already-prefixed data URIs → pass through
 * - URLs (http/https/blob) → pass through
 * - Empty/invalid → return empty string
 */
export function ensureAudioDataUri(b64OrUri: string, fallbackMime: string = 'audio/mpeg'): string {
  if (!b64OrUri) return '';
  const s = b64OrUri.trim();
  
  // Already a data URI with audio MIME
  if (s.startsWith('data:audio/')) return s;
  
  // Already a URL (http/https) or blob
  if (s.startsWith('http://') || s.startsWith('https://') || s.startsWith('blob:')) return s;
  
  // Raw base64 - add MIME prefix
  // Remove any existing data: prefix if malformed
  const cleanBase64 = s.replace(/^data:[^,]+,/, '');
  return `data:${fallbackMime};base64,${cleanBase64}`;
}

/**
 * Ensure image data has proper format
 * Already handles data URIs, URLs, and blob URLs
 */
export function ensureImageDataUri(uri: string): string {
  if (!uri) return '';
  const s = uri.trim();
  
  // Accept existing data URIs / http(s) / blob
  if (s.startsWith('data:') || s.startsWith('http') || s.startsWith('blob:')) return s;
  
  // If raw base64 for images (uncommon, but handle it)
  // Default to SVG if no clear indicator
  if (s.length > 100 && /^[A-Za-z0-9+/=]+$/.test(s.slice(0, 100))) {
    // Could add detection logic for PNG (iVBOR...) or JPEG (/9j/...) signatures
    return `data:image/svg+xml;base64,${s}`;
  }
  
  return s; // Pass through as-is
}

