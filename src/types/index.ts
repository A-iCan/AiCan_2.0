// Re-export all types from story.ts
export type {
  StorySlide,
  OpenStoryManifest,
  ExtractorAsset,
  ExtractorBundle
} from './story';

// Define StoryPage type (used by components and hooks)
export interface StoryPage {
  id?: string;
  text: string;
  imageUrl?: string | null;
  audioData?: string | null;
  error?: string;
}
