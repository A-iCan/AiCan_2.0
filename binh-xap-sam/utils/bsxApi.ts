/**
 * BSX API Client
 * 
 * Null-safe client for calling the /api/bsx endpoint
 */

export type Variant = "13" | "16" | "17";

export interface BsxArrangement {
  top: string[];
  middle: string[];
  bottom: string[];
  extra?: string[];
}

export interface BsxResponse {
  ok: boolean;
  arrangement?: BsxArrangement;
  error?: string;
  issues?: unknown[];
}

/**
 * Analyze a hand and get arrangement suggestion
 * 
 * @param cards Array of card strings (e.g., ["AS", "KH", ...])
 * @param manualCards Optional array of manually specified cards
 * @param variant Variant to use (13, 16, or 17 cards)
 * @returns Arrangement with null-safe defaults
 */
export async function analyze(
  cards: string[],
  manualCards: string[] = [],
  variant: Variant = "13"
): Promise<BsxArrangement> {
  try {
    const res = await fetch("/api/bsx", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ 
        cards: cards ?? [], 
        manualCards: manualCards ?? [], 
        variant 
      }),
    });

    const data = await res.json();
    
    if (!res.ok || data?.ok === false) {
      const message = data?.error || `HTTP ${res.status}`;
      throw new Error(message);
    }

    // Null-safe extraction with defaults
    const arr = data?.arrangement ?? {};
    return {
      top: Array.isArray(arr.top) ? arr.top : [],
      middle: Array.isArray(arr.middle) ? arr.middle : [],
      bottom: Array.isArray(arr.bottom) ? arr.bottom : [],
      extra: Array.isArray(arr.extra) ? arr.extra : undefined,
    };
  } catch (error) {
    console.error("BSX API error:", error);
    // Return empty arrangement on error
    return {
      top: [],
      middle: [],
      bottom: [],
    };
  }
}

/**
 * Check if arrangement is valid (has required cards)
 */
export function isValidArrangement(arrangement: BsxArrangement, variant: Variant = "13"): boolean {
  const hasTop = (arrangement?.top ?? []).length === 3;
  const hasMiddle = (arrangement?.middle ?? []).length === 5;
  const hasBottom = (arrangement?.bottom ?? []).length === 5;
  
  if (variant === "13") {
    return hasTop && hasMiddle && hasBottom;
  } else if (variant === "16") {
    const hasExtra = (arrangement?.extra ?? []).length === 3;
    return hasTop && hasMiddle && hasBottom && hasExtra;
  } else if (variant === "17") {
    const hasExtra = (arrangement?.extra ?? []).length === 4;
    return hasTop && hasMiddle && hasBottom && hasExtra;
  }
  
  return false;
}
