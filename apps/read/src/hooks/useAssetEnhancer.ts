// Asset Enhancer Hook - Progressive loading of images/audio
import { useEffect, useState } from 'react';
import { generatePageAssets } from '../utils/assetGenerator';
import type { StorySlide } from '../types/story';

export interface EnhancedPage extends StorySlide {
  isEnhancing?: boolean;
  enhancementError?: string;
}

/**
 * Hook to progressively enhance story pages with images and audio
 */
export function useAssetEnhancer(
  pages: StorySlide[],
  voice: string,
  enabled: boolean = true
): EnhancedPage[] {
  const [enhancedPages, setEnhancedPages] = useState<EnhancedPage[]>(pages);

  useEffect(() => {
    if (!enabled || !pages.length) return;

    // Initialize enhanced pages
    setEnhancedPages(pages.map(p => ({ ...p, isEnhancing: false })));

    // Enhance each page progressively
    pages.forEach(async (page, idx) => {
      // Skip if already has assets
      if (page.image && page.audio) return;

      try {
        // Mark as enhancing
        setEnhancedPages(prev => {
          const updated = [...prev];
          updated[idx] = { ...updated[idx], isEnhancing: true };
          return updated;
        });

        // Generate assets (uses caption/title as text)
        const text = page.caption || page.title || 'Story slide';
        const assets = await generatePageAssets(text, voice);

        // Update with assets (map GeneratedAssets properties to StorySlide properties)
        setEnhancedPages(prev => {
          const updated = [...prev];
          updated[idx] = {
            ...updated[idx],
            image: assets.imageUrl || page.image,
            audio: assets.audioData || page.audio,
            isEnhancing: false
          };
          return updated;
        });
      } catch (err) {
        console.error(`Enhancement failed for page ${idx}:`, err);
        setEnhancedPages(prev => {
          const updated = [...prev];
          updated[idx] = {
            ...updated[idx],
            isEnhancing: false,
            enhancementError: err instanceof Error ? err.message : 'Unknown error'
          };
          return updated;
        });
      }
    });
  }, [pages, voice, enabled]);

  return enhancedPages;
}
