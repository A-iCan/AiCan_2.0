import React from "react";
import { useStoryStore } from './store/useStoryStore';
import { PromptScreen } from './components/PromptScreen';
import { StoryViewer } from './components/StoryViewer';
import { AppCodeModal } from './components/AppCodeModal';

export const App = () => {
  // Visible runtime guard: ensure client key is wired when required
  const apiKey = (import.meta as any).env?.VITE_GEMINI_API_KEY as string | undefined;
  if (!apiKey) {
    return (
      <div style={{ padding: 16, fontFamily: "system-ui, sans-serif" }}>
        ⚠️ Setup incomplete: missing VITE_GEMINI_API_KEY. Create a file named <code>.env.local</code> at the repo root with
        <pre style={{ background: '#f5f5f5', padding: 8, borderRadius: 6, marginTop: 8 }}>VITE_GEMINI_API_KEY=YOUR_KEY</pre>
        Then restart the dev server.
      </div>
    );
  }

  const isLoading = useStoryStore(state => state.isLoading);
  const loadingMessage = useStoryStore(state => state.loadingMessage);
  const storyPages = useStoryStore(state => state.storyPages || []);
  const isAppCodeModalOpen = useStoryStore(state => state.isAppCodeModalOpen);

  if (isLoading) {
    return (
      <div className="storybook-container loading-screen">
        <div className="loader"></div>
        <p className="loading-message">{loadingMessage}</p>
        {isAppCodeModalOpen && <AppCodeModal />}
      </div>
    );
  }

  return (
    <>
      {storyPages.length > 0 ? <StoryViewer /> : <PromptScreen />}
      {isAppCodeModalOpen && <AppCodeModal />}
    </>
  );
};
