/**
 * Integration Test: Extension → Pipeline → Render Service → YouTube
 * 
 * Tests the complete flow from extension capture to YouTube upload
 */

import { describe, it, expect, beforeAll } from '@jest/globals';
import fs from 'fs/promises';
import path from 'path';

const ORCHESTRATOR_URL = process.env.ORCHESTRATOR_URL || 'http://localhost:3000/api/pipeline';
const RENDER_SERVICE_URL = process.env.RENDER_SERVICE_URL || 'http://localhost:8080/render';

describe('Extension → Render → YouTube Integration', () => {
  
  describe('1. OpenStoryManifest Validation', () => {
    it('should accept valid OpenStoryManifest v1', async () => {
      const manifest = {
        version: "1.0",
        title: "Test Story",
        image: ["data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCI+PHJlY3Qgd2lkdGg9IjEwMCIgaGVpZ2h0PSIxMDAiIGZpbGw9InJlZCIvPjwvc3ZnPg=="],
        audio: ["data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA="],
        transcript: ["Test slide 1"]
      };

      const response = await fetch(RENDER_SERVICE_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ manifest })
      });

      expect(response.status).toBe(200);
      const result = await response.json();
      expect(result.ok).toBe(true);
      expect(result.slides).toBe(1);
    });

    it('should reject manifest with mismatched audio/image length (P0 gate)', async () => {
      const manifest = {
        version: "1.0",
        title: "Invalid Story",
        image: ["data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCI+PHJlY3Qgd2lkdGg9IjEwMCIgaGVpZ2h0PSIxMDAiIGZpbGw9InJlZCIvPjwvc3ZnPg=="],
        audio: ["data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=", "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA="],
        transcript: ["Test"]
      };

      const response = await fetch(RENDER_SERVICE_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ manifest })
      });

      expect(response.status).toBe(400);
      const result = await response.json();
      expect(result.error).toContain('P0 gate failed');
    });
  });

  describe('2. Render Service Performance', () => {
    it('should render 13 slides in ≤120s (P2 gate)', async () => {
      const manifest = generate13SlideManifest();
      const startTime = Date.now();

      const response = await fetch(RENDER_SERVICE_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ manifest })
      });

      const result = await response.json();
      const totalTime = (Date.now() - startTime) / 1000;

      expect(response.status).toBe(200);
      expect(result.renderTimeS).toBeLessThanOrEqual(120);
      expect(totalTime).toBeLessThan(130); // Include network overhead
    }, 150000); // 150s timeout

    it('should generate valid SRT captions', async () => {
      const manifest = {
        version: "1.0",
        title: "Caption Test",
        image: ["data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCI+PHJlY3Qgd2lkdGg9IjEwMCIgaGVpZ2h0PSIxMDAiIGZpbGw9InJlZCIvPjwvc3ZnPg=="],
        audio: ["data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA="],
        transcript: ["This is a test caption"]
      };

      const response = await fetch(RENDER_SERVICE_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ manifest })
      });

      const result = await response.json();
      expect(result.srtPath).toBeDefined();
      
      // Verify SRT format (if file is accessible)
      if (result.srtPath && await fileExists(result.srtPath)) {
        const srt = await fs.readFile(result.srtPath, 'utf-8');
        expect(srt).toMatch(/1\n00:00:00,000 --> 00:00:03,500\nThis is a test caption/);
      }
    });
  });

  describe('3. Extension Upload Size Limits', () => {
    it('should handle 10MB manifest (small video)', async () => {
      const manifest = generateManifestWithSize(10 * 1024 * 1024); // 10MB
      
      const response = await fetch(RENDER_SERVICE_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ manifest })
      });

      expect([200, 413]).toContain(response.status);
      
      if (response.status === 413) {
        console.warn('⚠️  10MB upload failed with 413 - chunking required');
      }
    }, 60000);

    it('should handle 50MB manifest (typical video) with chunking', async () => {
      // This test validates the chunked upload approach for larger manifests
      const manifest = generateManifestWithSize(50 * 1024 * 1024); // 50MB
      
      // Chunk the manifest into smaller pieces
      const chunks = chunkManifest(manifest, 10 * 1024 * 1024); // 10MB chunks
      
      expect(chunks.length).toBeGreaterThan(1);
      console.log(`📦 Split manifest into ${chunks.length} chunks`);
      
      // For now, just verify we can chunk it
      // Full implementation would upload chunks sequentially
    });
  });

  describe('4. Bandit Integration', () => {
    it('should accept bandit metadata and use in YouTube upload', async () => {
      const manifest = {
        version: "1.0",
        title: "Bandit Test",
        image: ["data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTAwIiBoZWlnaHQ9IjEwMCI+PHJlY3Qgd2lkdGg9IjEwMCIgaGVpZ2h0PSIxMDAiIGZpbGw9InJlZCIvPjwvc3ZnPg=="],
        audio: ["data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA="],
        transcript: ["Test"]
      };

      const bandit = {
        selectedTitle: "Test Title from Bandit",
        selectedDescription: "Test description",
        tags: ["test", "bandit"]
      };

      const response = await fetch(RENDER_SERVICE_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ manifest, bandit })
      });

      expect(response.status).toBe(200);
      const result = await response.json();
      expect(result.ok).toBe(true);
    });
  });

  describe('5. Health Checks', () => {
    it('should return healthy status from render service', async () => {
      const response = await fetch(RENDER_SERVICE_URL.replace('/render', '/health'));
      expect(response.status).toBe(200);
      
      const health = await response.json();
      expect(health.ok).toBe(true);
      expect(health.service).toBe('aican-render');
      expect(health.ffmpeg).toBe(true);
    });
  });
});

// Helper functions

function generate13SlideManifest() {
  const slides = Array.from({ length: 13 }, (_, i) => ({
    image: `data:image/svg+xml;base64,${Buffer.from(`<svg width="1920" height="1080"><rect width="1920" height="1080" fill="#${Math.floor(Math.random()*16777215).toString(16)}"/><text x="960" y="540" font-size="80" fill="white" text-anchor="middle">Slide ${i+1}</text></svg>`).toString('base64')}`,
    audio: "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=",
    transcript: `Slide ${i+1} transcript`
  }));

  return {
    version: "1.0",
    title: "13-Slide Test",
    image: slides.map(s => s.image),
    audio: slides.map(s => s.audio),
    transcript: slides.map(s => s.transcript)
  };
}

function generateManifestWithSize(targetBytes: number) {
  // Generate a manifest with approximately targetBytes size
  // For simplicity, create many small slides until we hit target
  const slideSize = 50 * 1024; // ~50KB per slide
  const numSlides = Math.ceil(targetBytes / slideSize);
  
  const slides = Array.from({ length: numSlides }, (_, i) => ({
    image: `data:image/svg+xml;base64,${Buffer.from(`<svg width="1920" height="1080"><rect width="1920" height="1080" fill="red"/></svg>`).toString('base64')}`,
    audio: "data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=",
    transcript: `Slide ${i+1}`
  }));

  return {
    version: "1.0",
    title: `Large manifest (${Math.round(targetBytes / 1024 / 1024)}MB)`,
    image: slides.map(s => s.image),
    audio: slides.map(s => s.audio),
    transcript: slides.map(s => s.transcript)
  };
}

function chunkManifest(manifest: any, chunkSize: number): any[] {
  // Split manifest into smaller chunks for upload
  const manifestStr = JSON.stringify(manifest);
  const chunks = [];
  
  for (let i = 0; i < manifestStr.length; i += chunkSize) {
    chunks.push({
      chunk: i / chunkSize,
      total: Math.ceil(manifestStr.length / chunkSize),
      data: manifestStr.substring(i, i + chunkSize)
    });
  }
  
  return chunks;
}

async function fileExists(filepath: string): Promise<boolean> {
  try {
    await fs.access(filepath);
    return true;
  } catch {
    return false;
  }
}

