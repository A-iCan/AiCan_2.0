// Asset Enhancer Hook - Progressive loading of images/audio
import { useEffect, useState } from 'react';
import { generatePageAssets } from '../utils/assetGenerator';
import type { StoryPage } from '../types';

export interface EnhancedPage extends StoryPage {
  isEnhancing?: boolean;
  enhancementError?: string;
}

/**
 * Hook to progressively enhance story pages with images and audio
 */
export function useAssetEnhancer(
  pages: StoryPage[],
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
      if (page.imageUrl && page.audioData) return;

      try {
        // Mark as enhancing
        setEnhancedPages(prev => {
          const updated = [...prev];
          updated[idx] = { ...updated[idx], isEnhancing: true };
          return updated;
        });

        // Generate assets
        const assets = await generatePageAssets(page.text, voice);

        // Update with assets
        setEnhancedPages(prev => {
          const updated = [...prev];
          updated[idx] = {
            ...updated[idx],
            imageUrl: assets.imageUrl || page.imageUrl,
            audioData: assets.audioData || page.audioData,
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
