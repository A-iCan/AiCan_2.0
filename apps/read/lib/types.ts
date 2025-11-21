/**
 * Core types for AiCan Read v4 - Gemini Storybook Clone
 * Based on adversarial assessment recommendations
 */

export type StoryMetadata = {
  prompt: string;
  readingLevel?: 'preK' | 'K' | 'grade1' | 'grade2';
  pagesRequested?: number;
};

export type StorySlide = {
  id: string;
  text: string;
  image?: string;      // data URL or https URL
  audio?: string;      // data URL or https URL
  durationSec?: number;
};

export type OpenStoryManifest = {
  id?: string;
  title: string;
  author?: string;
  createdAt?: string;
  slides: StorySlide[];
  metadata?: StoryMetadata;
};

export type GenerateStoryRequest = {
  prompt: string;
  pages?: number;
  voice?: string;
  style?: string;
  readingLevel?: 'preK' | 'K' | 'grade1' | 'grade2';
};

export type GenerateStoryResponse = OpenStoryManifest;

export type StoryPlanPage = {
  id: string;
  text: string;
  image_prompt: string;
  audio_ssml: string;
  durationSec: number;
  safety_notes?: string[];
};

export type StoryPlan = {
  title: string;
  author?: string;
  theme_keywords: string[];
  reading_level: 'preK' | 'K' | 'grade1' | 'grade2';
  pages: StoryPlanPage[];
};
