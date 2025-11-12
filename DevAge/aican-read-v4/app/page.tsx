'use client';

import React, { useState } from 'react';
import PromptForm from '@/components/PromptForm';
import StoryViewer from '@/components/StoryViewer';
import type { OpenStoryManifest } from '@/lib/types';

export default function HomePage() {
  const [manifest, setManifest] = useState<OpenStoryManifest | null>(null);

  return (
    <main className="container mx-auto py-10">
      {!manifest ? (
        <PromptForm onManifest={setManifest} />
      ) : (
        <StoryViewer
          manifest={manifest}
          onRestart={() => setManifest(null)}
        />
      )}
    </main>
  );
}
