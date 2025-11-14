/**
 * TASK 4: Text De-duplication + Sanitization (Skeleton)
 * Correlation: s23-text-dedupe-sanitize-20251029
 * Owner: GH
 * Status: In Progress
 *
 * Purpose: Remove duplicate text blocks using Jaccard similarity
 * and sanitize HTML to prevent XSS
 */

export interface Page {
  page: number;
  text: string;
  hash?: string;
  isDuplicate?: boolean;
}

/**
 * Sanitize text by removing HTML tags and normalizing whitespace
 */
export function sanitize(text: string): string {
  return text
    .replace(/<[^>]*>/g, '') // Remove HTML tags
    .replace(/\s+/g, ' ')     // Normalize whitespace
    .trim();
}

/**
 * Compute Jaccard similarity between two texts
 * Threshold: 0.85 = 85% similarity indicates duplicate
 */
export function jaccardSimilarity(a: string, b: string): number {
  const tokensA = new Set(a.toLowerCase().split(/\s+/));
  const tokensB = new Set(b.toLowerCase().split(/\s+/));

  const intersection = new Set([...tokensA].filter(x => tokensB.has(x))).size;
  const union = new Set([...tokensA, ...tokensB]).size;

  return union > 0 ? intersection / union : 1;
}

/**
 * Deduplicate pages using Jaccard similarity
 * Returns only unique pages (similarity < 0.85)
 */
export function dedupeText(pages: Page[]): Page[] {
  const seenTexts = new Map<string, Page>();
  const deduped: Page[] = [];

  for (const page of pages) {
    // Sanitize: use textContent-safe extraction
    const cleanText = sanitize(page.text);

    // Compute Jaccard similarity with all seen texts
    let isDuplicate = false;
    for (const [_, seenPage] of seenTexts.entries()) {
      const similarity = jaccardSimilarity(cleanText, seenPage.text);

      if (similarity > 0.85) {
        // This is a duplicate, skip it
        isDuplicate = true;
        break;
      }
    }

    if (!isDuplicate) {
      const hash = hashText(cleanText);
      seenTexts.set(hash, page);
      deduped.push({
        ...page,
        text: cleanText,
        hash,
        isDuplicate: false
      });
    }
  }

  return deduped;
}

/**
 * Simple hash function for text (for caching)
 */
function hashText(text: string): string {
  let hash = 0;
  for (let i = 0; i < text.length; i++) {
    hash = ((hash << 5) - hash) + text.charCodeAt(i);
    hash = hash & hash; // Convert to 32bit integer
  }
  return hash.toString(16);
}

/**
 * Check if text appears to be an HTML injection attempt
 */
export function isHTMLInjection(text: string): boolean {
  return /<script|<iframe|javascript:|onerror|onload|onclick/gi.test(text);
}
