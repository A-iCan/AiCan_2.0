// OpenStoryManifest - Contract between extractor ⇄ store ⇄ viewer
// Per integration audit 2025-10-27

export type StorySlide = {
  id: string;
  title?: string;
  image?: string;     // absolute URL or blob/data url
  audio?: string;     // absolute URL or blob/data url
  caption?: string;
  durationSec?: number; // optional override for auto-advance
};

export type OpenStoryManifest = {
  title?: string;
  author?: string;
  createdAt?: string;
  slides: StorySlide[];
  meta?: Record<string, unknown>;
};

// Extractor Bundle - Backend → Frontend
export type ExtractorAsset = {
  originalUrl: string;
  localPath: string;     // e.g., assets/abcd1234.png
  contentType: string;
  base64: string;
  bytes: number;
};

export type ExtractorBundle = {
  metadata: { sourceUrl: string; fetchedAt: string; assetCount: number };
  html: string;             // rewritten (scripts removed, URLs rewritten to local paths)
  assets: ExtractorAsset[]; // network-captured assets
  originalToLocal: Record<string, string>;
  jsonBlocks: { id?: string; type?: string; json: unknown }[];
  storyCandidate?: unknown; // heuristic
};

