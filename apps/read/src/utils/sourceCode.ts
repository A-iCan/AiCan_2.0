export const TABS = ['index.js', 'src/main.tsx', 'index.html', 'index.css', 'api/generateStory.ts'];

export const fileContents: Record<string, string> = {
  'index.js': `import React from "react";
import { createRoot } from "react-dom/client";
import { App } from "./src/main.tsx";

const rootEl = document.getElementById("root");
if (!rootEl) {
  document.body.innerHTML = "<pre>Missing #root</pre>";
} else {
  createRoot(rootEl).render(<App />);
}
`,
  'index.html': `<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>Gemini Storybook</title>
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link href="https://fonts.googleapis.com/css2?family=Nunito:wght@400;700&family=Gochi+Hand&display=swap" rel="stylesheet" />
    <link rel="stylesheet" href="index.css" />

    <script type="importmap">
    {
      "imports": {
        "react": "https://esm.sh/react@18.3.1",
        "react-dom/client": "https://esm.sh/react-dom@18.3.1/client",
        "zustand": "https://esm.sh/zustand@4.5.2",
        "jspdf": "https://esm.sh/jspdf@2.5.1",
        "html2canvas": "https://esm.sh/html2canvas@1.4.1",
        "jszip": "https://esm.sh/jszip@3.10.1"
      }
    }
    </script>

    <script>
      (function () {
        function showOverlay(msg) {
          const el = document.createElement('pre');
          el.style.cssText = 'position:fixed;inset:0;z-index:99999;background:#111;color:#f66;margin:0;padding:16px;font:14px/1.4 ui-monospace,monospace;white-space:pre-wrap;overflow:auto';
          el.textContent = '[Runtime Error]\\\\n\\\\n' + msg;
          document.body.appendChild(el);
        }
        window.addEventListener('error', e => showOverlay(e.message + '\\\\n' + (e.error && e.error.stack || '')));
        window.addEventListener('unhandledrejection', e => showOverlay('Promise rejection: ' + (e.reason && (e.reason.stack || e.reason) || 'unknown')));
      })();
    </script>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="index.js"></script>
  </body>
</html>
`,
  'metadata.json': `{
  "name": "Gemini Storybook",
  "description": "An interactive storybook generator powered by Gemini. Creates stories with text, images, and audio from a single prompt.",
  "requestFramePermissions": []
}
`,
  'vercel.json': `{
  "functions": {
    "api/generateStory.ts": {
      "memory": 1024,
      "maxDuration": 60
    }
  }
}
`,
  'api/generateStory.ts': `import { GoogleGenAI, Type, Modality } from "@google/genai";

// This function runs on a server, not the browser.
// The API key is securely accessed from environment variables on the server.
const ai = new GoogleGenAI({ apiKey: process.env.GEMINI_API_KEY });

export default async function handler(req: Request) {
  if (req.method !== 'POST') {
    return new Response(JSON.stringify({ error: 'Method not allowed' }), { status: 405, headers: { 'Content-Type': 'application/json' } });
  }

  try {
    const { prompt, storyLength, voice, styleImage, characterImage } = await req.json();

    const directorSchema = {
      type: Type.OBJECT,
      properties: {
        title: { type: Type.STRING },
        style_prompt: { type: Type.STRING },
        palette_hex: { type: Type.ARRAY, items: { type: Type.STRING } },
        background_audio_prompt: { type: Type.STRING },
        pages: {
          type: Type.ARRAY,
          description: \`An array of exactly \${storyLength} pages for the story.\`,
          items: {
            type: Type.OBJECT,
            properties: {
              text: { type: Type.STRING },
              image_prompt: { type: Type.STRING }
            },
            required: ['text', 'image_prompt']
          }
        }
      },
      required: ['title', 'style_prompt', 'palette_hex', 'background_audio_prompt', 'pages']
    };
    
    const directorResponse = await ai.models.generateContent({
      model: "gemini-2.5-pro",
      contents: \`You are a creative director for a children's storybook. Based on the user's prompt, "\${prompt}", generate a complete creative brief. The story must have a title and exactly \${storyLength} pages. Provide a consistent style, color palette, and a prompt for a suitable ambient background audio track.\`,
      config: { responseMimeType: "application/json", responseSchema: directorSchema },
    });
    
    const directorData = JSON.parse(directorResponse.text || '{}');
    if (!directorData.pages) {
        throw new Error("Failed to generate story structure from the creative director model.");
    }
    const pages = directorData.pages;

    const bgmPromise = directorData.background_audio_prompt ?
      ai.models.generateContent({
          model: "gemini-2.5-flash-preview-tts",
          contents: [{ parts: [{ text: \`(Sound of \${directorData.background_audio_prompt} for 60 seconds)\` }] }],
          config: { responseModalities: [Modality.AUDIO] }
      }).then(res => res.candidates?.[0]?.content?.parts?.[0]?.inlineData?.data || null)
      .catch(err => { console.error("BGM generation failed:", err); return null; }) : Promise.resolve(null);

    const pageAssetPromises = pages.map(async (page: any) => {
        const fullImagePrompt = [page.image_prompt, directorData.style_prompt, \`Palette: \${directorData.palette_hex?.join(',')}\`].filter(Boolean).join('\\n');
        
        const imageParts: any[] = [];
        if (styleImage) {
            imageParts.push({ inlineData: { mimeType: styleImage.mimeType, data: styleImage.dataUrl.split(',')[1] } });
        }
        if (characterImage) {
            imageParts.push({ inlineData: { mimeType: characterImage.mimeType, data: characterImage.dataUrl.split(',')[1] } });
        }
        imageParts.push({ text: fullImagePrompt });

        const imagePromise = ai.models.generateContent({
            model: 'gemini-2.5-flash-image',
            contents: { parts: imageParts },
            config: { responseModalities: [Modality.IMAGE] }
        }).then(res => {
            const part = res.candidates?.[0]?.content?.parts?.[0];
            return part?.inlineData ? \`data:\${part.inlineData.mimeType};base64,\${part.inlineData.data}\` : null;
        }).catch(err => { console.error("Image generation failed:", err); return null; });

        const narrationPromise = ai.models.generateContent({
            model: "gemini-2.5-flash-preview-tts",
            contents: [{ parts: [{ text: page.text }] }],
            config: {
                responseModalities: [Modality.AUDIO],
                speechConfig: { voiceConfig: { prebuiltVoiceConfig: { voiceName: voice } } }
            }
        }).then(res => res.candidates?.[0]?.content?.parts?.[0]?.inlineData?.data || null)
        .catch(err => { console.error("Narration generation failed:", err); return null; });
        
        const [imageUrl, audioData] = await Promise.all([imagePromise, narrationPromise]);
        return { ...page, imageUrl, audioData };
    });

    const [backgroundAudioData, resolvedPages] = await Promise.all([bgmPromise, Promise.all(pageAssetPromises)]);

    const responsePayload = {
      title: directorData.title,
      pages: resolvedPages,
      backgroundAudioData,
    };

    return new Response(JSON.stringify(responsePayload), {
      headers: { 'Content-Type': 'application/json' },
      status: 200,
    });

  } catch (error: any) {
    console.error("Error in generateStory API:", error);
    return new Response(JSON.stringify({ error: 'Failed to generate story', details: error.message }), { status: 500, headers: { 'Content-Type': 'application/json' } });
  }
}

export const config = {
  runtime: 'edge',
};
`,
  'src/main.tsx': `import React from "react";
import { useStoryStore } from './store/useStoryStore';
import { PromptScreen } from './components/PromptScreen';
import { StoryViewer } from './components/StoryViewer';
import { AppCodeModal } from './components/AppCodeModal';

export const App = () => {
  const isLoading = useStoryStore(state => state.isLoading);
  const loadingMessage = useStoryStore(state => state.loadingMessage);
  const storyPages = useStoryStore(state => state.storyPages);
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
`,
  'index.css': `:root {
  /* Elevated Color Palette */
  --primary-bg: #fdf6e3; /* Softer, warmer background */
  --storybook-bg: #ffffff;
  --text-color: #5d5d5d; /* Softer text color */
  --primary-accent: #e57373; /* A friendly, softer red */
  --secondary-accent: #4db6ac;
  --tertiary-accent: #f5f5f5; /* Lighter tertiary for subtle UI */
  --font-body: "Nunito", sans-serif;
  --font-title: "Gochi Hand", cursive;
  --shadow: 0 10px 30px rgba(0, 0, 0, 0.1);
  --border-radius: 16px; /* A rounder, friendlier radius */
}

* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

body {
  font-family: var(--font-body);
  background-color: var(--primary-bg);
  color: var(--text-color);
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  padding: 1rem;
  overflow: hidden; /* Prevent scrollbars during animations */
}

#root {
  width: 100%;
  max-width: 900px;
  height: 90vh;
  max-height: 700px; /* A bit more vertical room */
  display: flex;
  flex-direction: column;
}

.storybook-container {
  background-color: var(--storybook-bg);
  border-radius: var(--border-radius);
  box-shadow: var(--shadow);
  padding: 2rem;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  text-align: center;
  flex-grow: 1;
  position: relative;
  /* ✨ NEW: Add a transition for the container itself */
  transition: transform 0.5s cubic-bezier(0.25, 0.8, 0.25, 1),
              box-shadow 0.5s cubic-bezier(0.25, 0.8, 0.25, 1);
}


/* ✨ NEW: Title with animation */
.title {
  font-family: var(--font-title);
  font-size: 3.5rem;
  color: var(--primary-accent);
  margin-bottom: 1rem;
  text-shadow: 2px 2px 0px rgba(0, 0, 0, 0.05);
  animation: title-wobble 5s ease-in-out infinite;
}

@keyframes title-wobble {
  0%, 100% { transform: rotate(-1deg); }
  50% { transform: rotate(1deg); }
}

.prompt-screen p {
  font-size: 1.1rem;
  margin-bottom: 1.5rem;
  max-width: 500px;
}

.prompt-input {
  width: 100%;
  max-width: 500px;
  padding: 1rem;
  border: 2px solid #ddd;
  border-radius: var(--border-radius);
  font-size: 1rem;
  font-family: var(--font-body);
  margin-bottom: 1rem;
  transition: border-color 0.2s;
}

.prompt-input:focus {
  outline: none;
  border-color: var(--secondary-accent);
}

/* --- BUTTONS --- */
/* ✨ NEW: A more playful, tactile button style */
.btn {
  padding: 1rem 2.5rem;
  border: none;
  border-radius: 50px;
  font-size: 1.2rem;
  font-weight: 700;
  cursor: pointer;
  color: white;
  display: inline-flex;
  justify-content: center;
  align-items: center;
  position: relative;
  overflow: hidden;
  transition: transform 0.15s ease, box-shadow 0.15s ease;
  will-change: transform;
}


.btn:hover:not(:disabled) {
  transform: translateY(-4px);
  box-shadow: 0 8px 25px rgba(0, 0, 0, 0.15);
}

.btn:active:not(:disabled) {
  transform: translateY(-1px) scale(0.98);
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
}


.btn:disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.btn-primary {
  background: linear-gradient(145deg, #ff8a80, #e57373);
  margin-top: 1.5rem;
  box-shadow: 0 4px 15px -5px #e57373;
}


.btn-secondary {
  background-color: var(--secondary-accent);
}

.btn-tertiary {
  background-color: var(--tertiary-accent);
  color: #333;
  padding: 0;
  width: 44px;
  height: 44px;
  border-radius: 50%; /* ensure it's a circle */
}

.btn-tertiary:hover:not(:disabled) {
  background-color: #d0d0d0;
}

.top-right-btn {
  position: absolute;
  top: 1rem;
  right: 1rem;
}


/* Loading Screen */
.loading-screen {
  gap: 1.5rem;
}

.loader {
  width: 50px;
  height: 50px;
  border: 5px solid var(--primary-bg);
  border-top: 5px solid var(--secondary-accent);
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

.mini-loader {
  width: 20px;
  height: 20px;
  border: 3px solid rgba(0,0,0,0.2);
  border-top: 3px solid var(--text-color);
  border-radius: 50%;
  animation: spin 1s linear infinite;
}


@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.loading-message {
  font-size: 1.2rem;
  font-weight: 700;
  color: var(--text-color);
}

/* Customization Options */
.options-container {
  display: flex;
  justify-content: center;
  gap: 2rem;
  width: 100%;
  max-width: 500px;
  margin-bottom: 1rem;
}

.option-control {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.option-control label {
  font-weight: 700;
  font-size: 1rem;
  color: #555;
}

.option-control select {
  font-family: var(--font-body);
  font-weight: 700;
  font-size: 1rem;
  padding: 0.5rem 0.75rem;
  border-radius: 8px;
  border: 2px solid #ddd;
  background-color: #fff;
  cursor: pointer;
  transition: border-color 0.2s;
}

.option-control select:focus {
  outline: none;
  border-color: var(--secondary-accent);
}


/* Reference Image Uploader */
.reference-images-container {
  display: flex;
  gap: 1rem;
  justify-content: center;
  width: 100%;
  max-width: 500px;
}

.image-uploader {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
}

.uploader-label {
  font-size: 0.9rem;
  font-weight: 700;
  color: #666;
}

.file-input-label {
  width: 100%;
  height: 100px;
  border: 2px dashed #ddd;
  border-radius: var(--border-radius);
  display: flex;
  justify-content: center;
  align-items: center;
  cursor: pointer;
  transition: border-color 0.2s, background-color 0.2s;
  font-weight: 700;
  color: #aaa;
}

.file-input-label:hover {
  border-color: var(--secondary-accent);
  background-color: #f9f9f9;
}

.file-input-label input[type="file"] {
  display: none;
}

.image-preview-wrapper {
  position: relative;
  width: 100%;
  height: 100px;
}

.image-preview {
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: var(--border-radius);
  border: 2px solid #ddd;
}

.remove-image-btn {
  position: absolute;
  top: -5px;
  right: -5px;
  width: 24px;
  height: 24px;
  background-color: var(--primary-accent);
  color: white;
  border: none;
  border-radius: 50%;
  cursor: pointer;
  font-size: 1rem;
  font-weight: bold;
  display: flex;
  justify-content: center;
  align-items: center;
  line-height: 1;
  box-shadow: 0 1px 3px rgba(0,0,0,0.2);
  transition: transform 0.2s, background-color 0.2s;
}

.remove-image-btn:hover {
  transform: scale(1.1);
  background-color: #e05a5a;
}


/* Story View */
.story-view {
  padding: 1rem;
  overflow: hidden;
  justify-content: flex-end;
}

/* ✨ NEW: Initial "book open" animation */
.story-view.book-enter {
  animation: book-open 0.8s cubic-bezier(0.6, -0.28, 0.735, 0.045) forwards;
}

@keyframes book-open {
  0% {
    transform: scale(0.8) rotateY(-20deg);
    opacity: 0;
  }
  100% {
    transform: scale(1) rotateY(0deg);
    opacity: 1;
  }
}


.book-wrapper {
  flex-grow: 1;
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.book {
  width: 100%;
  height: 100%;
  display: flex;
  box-shadow: 0 5px 25px rgba(0,0,0,0.15);
  border-radius: 6px;
  /* ✨ NEW: Add perspective for 3D page turn effect */
  perspective: 2000px;
}

.page {
  width: 50%;
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  background: var(--storybook-bg);
  padding: 2rem;
  cursor: pointer;
  /* ✨ NEW: Add a subtle texture and transition */
  background-image: linear-gradient(to right, rgba(0,0,0,0.02) 0%, rgba(0,0,0,0) 10%);
  transition: transform 0.5s cubic-bezier(0.25, 0.8, 0.25, 1),
              filter 0.3s ease;
}

.page:hover {
  filter: brightness(0.98);
}

.left-page {
  border-top-left-radius: 6px;
  border-bottom-left-radius: 6px;
}

.right-page {
  border-top-right-radius: 6px;
  border-bottom-right-radius: 6px;
}

.book-spine {
  width: 4px;
  height: 100%;
  background: #e0e0e0;
  box-shadow: inset 0 0 4px rgba(0,0,0,0.1);
}

.page-image {
  width: 100%;
  height: 100%;
  object-fit: contain;
  border-radius: 4px;
}

.image-placeholder {
    display: flex;
    justify-content: center;
    align-items: center;
    width: 100%;
    height: 100%;
    background-color: #f0f0f0;
    color: #ccc;
    font-family: var(--font-title);
    font-size: 2rem;
    border-radius: 4px;
}

.page-text {
  font-size: 1.2rem;
  line-height: 1.7;
  text-align: left;
  overflow-y: auto;
  height: 100%;
  width: 100%;
}

.page-error {
  color: var(--primary-accent);
  font-size: 0.9rem;
  font-weight: 700;
  margin-top: 1rem;
  flex-shrink: 0;
}


.nav-btn {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  background: rgba(255, 255, 255, 0.9);
  border: none;
  border-radius: 50%;
  width: 44px;
  height: 44px;
  cursor: pointer;
  display: flex;
  justify-content: center;
  align-items: center;
  font-size: 1.8rem;
  box-shadow: 0 2px 8px rgba(0,0,0,0.15);
  transition: transform 0.2s, background-color 0.2s;
  z-index: 10;
  color: #555;
}

.nav-btn:hover {
    transform: translateY(-50%) scale(1.1);
    background-color: white;
}
.nav-btn:disabled {
  opacity: 0.3;
  cursor: default;
}

.prev-btn { left: 2rem; }
.next-btn { right: 2rem; }

.controls {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  width: 100%;
  padding: 1rem 0 0 0;
  flex-shrink: 0;
}

.page-indicator {
  font-size: 1rem;
  font-weight: 700;
  text-align: left;
}

.audio-controls {
  justify-self: center;
  display: flex;
  align-items: center;
  gap: 1rem;
}

.audio-controls .play-pause-btn {
  background: none;
  border: none;
  font-size: 2.5rem;
  cursor: pointer;
  color: var(--secondary-accent);
  line-height: 1;
  padding: 0;
  width: 44px; /* Ensure consistent size */
  height: 44px; /* Ensure consistent size */
  display: flex;
  justify-content: center;
  align-items: center;
}

.playback-speed-control {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.playback-speed-control label {
  font-size: 0.9rem;
  color: #555;
  font-weight: normal;
}

.playback-speed-control select {
  font-family: var(--font-body);
  font-weight: 700;
  font-size: 0.9rem;
  padding: 0.25rem 0.5rem;
  border-radius: 6px;
  border: 1px solid #ccc;
  background-color: #fff;
  cursor: pointer;
  -webkit-appearance: none;
  -moz-appearance: none;
  appearance: none;
  padding-right: 1.75rem;
  background-image: url("data:image/svg+xml,%3csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3e%3cpath fill='none' stroke='%23343a40' stroke-linecap='round' stroke-linejoin='round' stroke-width='2' d='M2 5l6 6 6-6'/%3e%3c/svg%3e");
  background-repeat: no-repeat;
  background-position: right 0.5rem center;
  background-size: 0.8em;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.playback-speed-control select:focus {
  outline: none;
  border-color: var(--secondary-accent);
  box-shadow: 0 0 0 2px rgba(78, 205, 196, 0.3);
}

.action-buttons {
    display: flex;
    justify-content: flex-end;
    align-items: center;
    gap: 0.75rem;
}

/* Code Modal Styles */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background-color: rgba(0, 0, 0, 0.6);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
  padding: 1rem;
}

.modal-content {
  background: white;
  padding: 2rem;
  border-radius: var(--border-radius);
  box-shadow: 0 5px 20px rgba(0,0,0,0.25);
  width: 100%;
  max-width: 700px;
  max-height: 85vh;
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #eee;
  padding-bottom: 1rem;
  margin-bottom: 1rem;
  flex-shrink: 0;
}

.modal-header h2 {
  font-family: var(--font-title);
  font-size: 1.8rem;
  color: var(--primary-accent);
  margin: 0;
}

.close-modal-btn {
  background: none;
  border: none;
  font-size: 2.5rem;
  cursor: pointer;
  color: #aaa;
  line-height: 1;
}

.close-modal-btn:hover {
  color: var(--text-color);
}

.modal-body {
  overflow-y: auto;
  flex-grow: 1;
  /* Add this for structure */
  display: flex;
  flex-direction: column;
}

.modal-body p {
    margin-bottom: 1rem;
    font-size: 1rem;
    text-align: left;
    color: #555;
    flex-shrink: 0;
}

.modal-body pre {
  background-color: #f0f4f8;
  padding: 1rem;
  border-radius: 8px;
  /* Let it grow and scroll */
  flex-grow: 1;
  overflow-y: auto;
  white-space: pre-wrap;
  word-wrap: break-word;
}

.modal-body code {
  font-family: 'Courier New', Courier, monospace;
  font-size: 0.9rem;
  text-align: left;
  display: block;
  color: #333;
}

.modal-footer {
  padding-top: 1rem;
  margin-top: 1rem;
  border-top: 1px solid #eee;
  display: flex;
  justify-content: flex-end;
  flex-shrink: 0;
}

/* App Code Modal Tabs */
.modal-tabs {
  display: flex;
  border-bottom: 2px solid #eee;
  margin-bottom: 1rem;
  flex-shrink: 0;
}
.modal-tab {
  padding: 0.75rem 1.5rem;
  cursor: pointer;
  border: none;
  background: none;
  font-size: 1rem;
  font-weight: 700;
  color: #888;
  border-bottom: 2px solid transparent;
  margin-bottom: -2px;
  transition: color 0.2s, border-color 0.2s;
}
.modal-tab:hover {
  color: var(--secondary-accent);
}
.modal-tab.active {
  color: var(--primary-accent);
  border-bottom-color: var(--primary-accent);
}


/* Animations */
/* ✨ REFACTORED: Smoother, more realistic page turns */
.book-wrapper.page-exit-left .book { animation: slideOutLeft 0.5s ease-in-out forwards; }
.book-wrapper.page-enter-right .book { animation: slideInRight 0.5s ease-in-out forwards; }
.book-wrapper.page-exit-right .book { animation: slideOutRight 0.5s ease-in-out forwards; }
.book-wrapper.page-enter-left .book { animation: slideInLeft 0.5s ease-in-out forwards; }

@keyframes slideOutLeft {
  to { transform: translateX(-50%) rotateY(30deg) scale(0.9); opacity: 0; }
}
@keyframes slideInRight {
  from { transform: translateX(50%) rotateY(-30deg) scale(0.9); opacity: 0; }
  to { transform: translateX(0) rotateY(0) scale(1); opacity: 1; }
}
@keyframes slideOutRight {
  to { transform: translateX(50%) rotateY(-30deg) scale(0.9); opacity: 0; }
}
@keyframes slideInLeft {
  from { transform: translateX(-50%) rotateY(30deg) scale(0.9); opacity: 0; }
  to { transform: translateX(0) rotateY(0) scale(1); opacity: 1; }
}


@media (max-width: 800px) {
  .book { flex-direction: column; }
  .page { width: 100%; height: 50%; padding: 1rem; }
  .left-page {
    border-radius: 6px 6px 0 0;
    border-bottom: 2px solid #f0f0f0;
  }
  .right-page { border-radius: 0 0 6px 6px; }
  .book-spine { display: none; }
  .page-text { font-size: 1.1rem; }
  .nav-btn { top: calc(50% - 2rem); }
  .prev-btn { left: 0.5rem; }
  .next-btn { right: 0.5rem; }

  /* Vertical animations for mobile */
  .book-wrapper.page-exit-left .book,
  .book-wrapper.page-exit-right .book { animation-name: slideOutTop; }
  .book-wrapper.page-enter-right .book,
  .book-wrapper.page-enter-left .book { animation-name: slideInBottom; }

  /* ✨ REFACTORED: Smoother vertical animations */
  @keyframes slideOutTop { to { transform: translateY(-50%) rotateX(30deg) scale(0.9); opacity: 0; } }
  @keyframes slideInBottom { from { transform: translateY(50%) rotateX(-30deg) scale(0.9); opacity: 0; } to { transform: translateY(0) rotateX(0) scale(1); opacity: 1; } }
}

@media (max-width: 600px) {
  body { padding: 0.5rem; }
  #root { height: 95vh; }
  .storybook-container { padding: 1rem; }
  .title { font-size: 2.5rem; }
  .controls { 
    grid-template-columns: 1fr;
    gap: 1rem;
    padding-top: 1rem; 
  }
  .page-indicator { text-align: center; }
  .action-buttons { justify-content: center; }
  .btn-secondary { margin-top: 0; }
}
`,
  'src/store/useStoryStore.ts': `import { create } from 'zustand';
import jsPDF from 'jspdf';
import html2canvas from 'html2canvas';
import JSZip from 'jszip';
import { decode, decodeAudioData } from '../utils/audio';
import { fileContents, TABS } from '../utils/sourceCode';

type ImageState = { dataUrl: string; mimeType: string; } | null;

interface StoryState {
  prompt: string;
  isLoading: boolean;
  loadingMessage: string;
  storyPages: any[];
  storyTitle: string;
  isDownloading: boolean;
  currentPage: number;
  isStoryPlaying: boolean;
  playbackRate: number;
  isAnimating: boolean;
  animationClass: string;
  styleImage: ImageState;
  characterImage: ImageState;
  isCodeModalOpen: boolean;
  copyButtonText: string;
  isAppCodeModalOpen: boolean;
  activeCodeTab: string;
  appCodeCopyText: string;
  storyLength: number;
  voice: string;
  backgroundAudioData: string | null;
  isBgmMuted: boolean;
  isDownloadingCode: boolean;
  
  setPrompt: (p: string) => void;
  setStoryLength: (l: number) => void;
  setVoice: (v: string) => void;
  setStyleImage: (img: ImageState) => void;
  setCharacterImage: (img: ImageState) => void;
  setIsCodeModalOpen: (isOpen: boolean) => void;
  setIsAppCodeModalOpen: (isOpen: boolean) => void;
  setActiveCodeTab: (tab: string) => void;
  setPlaybackRate: (rate: number) => void;
  
  handleFileChange: (e: React.ChangeEvent<HTMLInputElement>, setImageState: (img: ImageState) => void) => void;
  handleGenerateStory: () => Promise<void>;
  resetState: () => void;
  handleDownload: () => Promise<void>;
  handlePageTurn: (direction: 'next' | 'prev') => void;
  toggleStoryPlayback: () => void;
  toggleBgm: () => void;
  handleCopyCode: () => void;
  handleCopyAppCode: () => void;
  handleDownloadCode: () => Promise<void>;
  
  playNarrationForCurrentPage: () => void;
  setupAndPlayBgm: () => void;
}

const audioRefs: {
  narrationAudioContext: AudioContext | null,
  narrationAudioSource: AudioBufferSourceNode | null,
  bgmAudioContext: AudioContext | null,
  bgmAudioSource: AudioBufferSourceNode | null,
  bgmGainNode: GainNode | null
} = {
  narrationAudioContext: null,
  narrationAudioSource: null,
  bgmAudioContext: null,
  bgmAudioSource: null,
  bgmGainNode: null
};

export const useStoryStore = create<StoryState>((set, get) => ({
  prompt: "",
  isLoading: false,
  loadingMessage: "",
  storyPages: [],
  storyTitle: "",
  isDownloading: false,
  currentPage: 0,
  isStoryPlaying: false,
  playbackRate: 1,
  isAnimating: false,
  animationClass: '',
  styleImage: null,
  characterImage: null,
  isCodeModalOpen: false,
  copyButtonText: 'Copy Code',
  isAppCodeModalOpen: false,
  activeCodeTab: TABS[0],
  appCodeCopyText: 'Copy Code',
  storyLength: 5,
  voice: 'Kore',
  backgroundAudioData: null,
  isBgmMuted: false,
  isDownloadingCode: false,

  setPrompt: (prompt) => set({ prompt }),
  setStoryLength: (storyLength) => set({ storyLength }),
  setVoice: (voice) => set({ voice }),
  setStyleImage: (styleImage) => set({ styleImage }),
  setCharacterImage: (characterImage) => set({ characterImage }),
  setIsCodeModalOpen: (isCodeModalOpen) => set({ isCodeModalOpen }),
  setIsAppCodeModalOpen: (isAppCodeModalOpen) => set({ isAppCodeModalOpen }),
  setActiveCodeTab: (activeCodeTab) => set({ activeCodeTab }),
  setPlaybackRate: (playbackRate) => {
    set({ playbackRate });
    if (audioRefs.narrationAudioSource && audioRefs.narrationAudioContext?.state === 'running') {
      audioRefs.narrationAudioSource.playbackRate.value = playbackRate;
    }
  },

  handleFileChange: (e, setImageState) => {
    const file = e.target.files?.[0];
    if (file && file.type.startsWith('image/')) {
      const reader = new FileReader();
      reader.onloadend = () => {
        setImageState({
          dataUrl: reader.result as string,
          mimeType: file.type,
        });
      };
      reader.readAsDataURL(file);
    }
  },
  
  handleGenerateStory: async () => {
    const { prompt, storyLength, voice, resetState, styleImage, characterImage } = get();
    if (!prompt.trim()) return;
    
    resetState();
    set({ isLoading: true, loadingMessage: "Consulting the creative director..." });

    try {
      const response = await fetch('/api/generateStory', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt, storyLength, voice, styleImage, characterImage }),
      });

      // Don't assume JSON – check first
      const body = await response.text();
      if (!response.ok) {
        throw new Error(\`API \${response.status}: \${body.slice(0,200)}\`);
      }
      
      let data;
      try {
        data = JSON.parse(body);
      } catch {
        throw new Error(\`Non-JSON response from API: \${body.slice(0,200)}\`);
      }

      set({
        isLoading: false,
        storyTitle: data.title,
        storyPages: data.pages,
        backgroundAudioData: data.backgroundAudioData,
      });

      if (data.backgroundAudioData) {
          get().setupAndPlayBgm();
      }

    } catch (error: any) {
      console.error("Story generation failed:", error);
      alert(\`Oops! Something went wrong while creating your story. Error: \${error.message}\`);
      get().resetState();
    }
  },
  
  resetState: () => {
    if (audioRefs.narrationAudioSource) { audioRefs.narrationAudioSource.onended = null; audioRefs.narrationAudioSource.stop(); }
    if (audioRefs.narrationAudioContext?.state !== 'closed') { audioRefs.narrationAudioContext?.close(); }
    if (audioRefs.bgmAudioSource) { audioRefs.bgmAudioSource.stop(); }
    if (audioRefs.bgmAudioContext?.state !== 'closed') { audioRefs.bgmAudioContext?.close(); }
    
    audioRefs.narrationAudioContext = null;
    audioRefs.narrationAudioSource = null;
    audioRefs.bgmAudioContext = null;
    audioRefs.bgmAudioSource = null;
    audioRefs.bgmGainNode = null;

    set({
      prompt: "",
      isLoading: false,
      storyPages: [],
      storyTitle: "",
      currentPage: 0,
      isStoryPlaying: false,
      styleImage: null,
      characterImage: null,
      backgroundAudioData: null,
      isBgmMuted: false,
    });
  },

  handleDownload: async () => {
    set({ isDownloading: true });
    const { storyPages, storyTitle } = get();

    const printContainer = document.createElement('div');
    printContainer.style.position = 'absolute';
    printContainer.style.left = '-9999px';
    printContainer.style.width = '900px';
    printContainer.style.height = '650px';
    document.body.appendChild(printContainer);

    const pdf = new jsPDF({
      orientation: 'landscape',
      unit: 'px',
      format: [900, 650]
    });

    try {
      for (let i = 0; i < storyPages.length; i++) {
        const pageData = storyPages[i];
        
        const pageHtml = \`
          <div style="width: 900px; height: 650px; display: flex; font-family: 'Nunito', sans-serif; background: #fff;">
            <div style="width: 50%; height: 100%; padding: 32px; display: flex; justify-content: center; align-items: center; box-sizing: border-box;">
              \${pageData.imageUrl ? 
                \`<img src="\${pageData.imageUrl}" style="max-width: 100%; max-height: 100%; object-fit: contain;" />\` :
                \`<div style="width: 100%; height: 100%; background: #f0f0f0; display: flex; justify-content: center; align-items: center; color: #ccc; font-size: 2rem;">Image not available</div>\`
              }
            </div>
            <div style="width: 50%; height: 100%; padding: 32px; text-align: left; font-size: 1.2rem; line-height: 1.7; color: #5d5d5d; box-sizing: border-box; display: flex; align-items: center;">
              <p>\${pageData.text}</p>
            </div>
          </div>
        \`;
        printContainer.innerHTML = pageHtml;
        
        await new Promise(resolve => {
          const img = printContainer.querySelector('img');
          if (img) {
            img.onload = () => setTimeout(resolve, 50);
            img.onerror = () => setTimeout(resolve, 50);
          } else {
            resolve(true);
          }
          setTimeout(() => resolve(true), 1000);
        });

        const canvas = await html2canvas(printContainer, {
          scale: 2,
          useCORS: true,
          logging: false,
          width: 900,
          height: 650
        });

        const imgData = canvas.toDataURL('image/jpeg', 0.9);
        if (i > 0) {
          pdf.addPage([900, 650], 'landscape');
        }
        pdf.addImage(imgData, 'JPEG', 0, 0, 900, 650);
      }
      pdf.save(\`\${storyTitle.replace(/ /g, '_') || 'storybook'}.pdf\`);
    } catch (error) {
      console.error("Failed to generate PDF:", error);
      alert("Sorry, there was an error creating the PDF.");
    } finally {
      document.body.removeChild(printContainer);
      set({ isDownloading: false });
    }
  },
  
  handlePageTurn: (direction) => {
    const { isAnimating, currentPage, storyPages, isStoryPlaying } = get();
    if (isAnimating) return;

    if (audioRefs.narrationAudioSource) {
      audioRefs.narrationAudioSource.onended = null;
      audioRefs.narrationAudioSource.stop();
      audioRefs.narrationAudioSource = null;
    }

    const nextPage = direction === 'next' ? currentPage + 1 : currentPage - 1;
    if (nextPage < 0 || nextPage >= storyPages.length) return;

    set({ isAnimating: true, animationClass: direction === 'next' ? 'page-exit-left' : 'page-exit-right' });

    setTimeout(() => {
        set({ currentPage: nextPage, animationClass: direction === 'next' ? 'page-enter-right' : 'page-enter-left' });
        if(isStoryPlaying) {
          get().playNarrationForCurrentPage();
        }
        setTimeout(() => {
            set({ animationClass: '', isAnimating: false });
        }, 500); 
    }, 500);
  },

  toggleStoryPlayback: async () => {
    const { isStoryPlaying, playNarrationForCurrentPage } = get();
    
    if (isStoryPlaying) {
      if (audioRefs.narrationAudioSource) {
        audioRefs.narrationAudioSource.stop();
        audioRefs.narrationAudioSource = null;
      }
      if(audioRefs.narrationAudioContext) await audioRefs.narrationAudioContext.suspend();
      set({ isStoryPlaying: false });
    } else {
      if (!audioRefs.narrationAudioContext || audioRefs.narrationAudioContext.state === 'closed') {
        audioRefs.narrationAudioContext = new (window.AudioContext || (window as any).webkitAudioContext)({ sampleRate: 24000 });
      }
      await audioRefs.narrationAudioContext.resume();
      set({ isStoryPlaying: true });
      playNarrationForCurrentPage();
    }
  },

  playNarrationForCurrentPage: async () => {
    const { storyPages, currentPage, playbackRate, handlePageTurn } = get();
    const pageData = storyPages[currentPage];
    if (!pageData || !pageData.audioData || get().isAnimating) return;

    const audioContext = audioRefs.narrationAudioContext;
    if (!audioContext || audioContext.state !== 'running') {
      set({ isStoryPlaying: false });
      return;
    }
    if (audioRefs.narrationAudioSource) audioRefs.narrationAudioSource.stop();

    const audioBuffer = await decodeAudioData(decode(pageData.audioData), audioContext, 24000, 1).catch(() => null);
    if (!audioBuffer) {
        set({ isStoryPlaying: false });
        return;
    }

    const source = audioContext.createBufferSource();
    source.buffer = audioBuffer;
    source.connect(audioContext.destination);
    source.playbackRate.value = playbackRate;
    source.onended = () => {
        audioRefs.narrationAudioSource = null;
        const { isStoryPlaying, currentPage, storyPages } = get();
        if (isStoryPlaying && currentPage < storyPages.length - 1) {
            handlePageTurn('next');
        } else if (isStoryPlaying && currentPage >= storyPages.length - 1) {
            set({ isStoryPlaying: false });
        }
    };
    source.start(0);
    audioRefs.narrationAudioSource = source;
  },

  setupAndPlayBgm: async () => {
    const { backgroundAudioData } = get();
    if (!backgroundAudioData || audioRefs.bgmAudioContext) return;
    
    const audioContext = new (window.AudioContext || (window as any).webkitAudioContext)({ sampleRate: 24000 });
    audioRefs.bgmAudioContext = audioContext;
    const gainNode = audioContext.createGain();
    audioRefs.bgmGainNode = gainNode;
    gainNode.gain.value = get().isBgmMuted ? 0 : 0.3;
    gainNode.connect(audioContext.destination);
    
    const audioBuffer = await decodeAudioData(decode(backgroundAudioData), audioContext, 24000, 1).catch(() => null);
    if (audioBuffer) {
      const source = audioContext.createBufferSource();
      source.buffer = audioBuffer;
      source.loop = true;
      source.connect(gainNode);
      source.start(0);
      audioRefs.bgmAudioSource = source;
    }
  },

  toggleBgm: () => {
    if (!audioRefs.bgmGainNode || !audioRefs.bgmAudioContext) return;
    const newMutedState = !get().isBgmMuted;
    set({ isBgmMuted: newMutedState });
    audioRefs.bgmGainNode.gain.exponentialRampToValueAtTime(newMutedState ? 0.0001 : 0.3, audioRefs.bgmAudioContext.currentTime + 0.5);
  },

  handleCopyCode: () => {
    const { storyTitle, storyPages } = get();
    const storyDataJson = JSON.stringify({
      title: storyTitle,
      pages: storyPages.map(p => ({
          text: p.text,
          imageUrl: p.imageUrl,
          audioData: p.audioData ? '...base64_data...' : null
      }))
    }, null, 2);
    navigator.clipboard.writeText(storyDataJson).then(() => {
        set({ copyButtonText: 'Copied!'});
        setTimeout(() => set({ copyButtonText: 'Copy Code'}), 2000);
    });
  },

  handleCopyAppCode: () => {
    navigator.clipboard.writeText(fileContents[get().activeCodeTab as keyof typeof fileContents]).then(() => {
      set({ appCodeCopyText: 'Copied!' });
      setTimeout(() => set({ appCodeCopyText: 'Copy Code' }), 2000);
    });
  },
  
  handleDownloadCode: async () => {
    set({ isDownloadingCode: true });
    try {
      const zip = new JSZip();
      for (const [path, content] of Object.entries(fileContents)) {
        zip.file(path, content);
      }
      const zipBlob = await zip.generateAsync({ type: 'blob' });
      const url = URL.createObjectURL(zipBlob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'gemini-storybook-code.zip';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch(err) {
      console.error("Failed to create zip file", err);
      alert("Sorry, there was an error creating the zip file.");
    } finally {
      set({ isDownloadingCode: false });
    }
  }
}));
`,
  'src/components/PromptScreen.tsx': `import React from "react";
import { useStoryStore } from '../store/useStoryStore';

export const PromptScreen: React.FC = () => {
  const { 
    prompt, setPrompt, storyLength, setStoryLength, voice, setVoice,
    styleImage, setStyleImage, characterImage, setCharacterImage,
    handleFileChange, handleGenerateStory, setIsAppCodeModalOpen 
  } = useStoryStore();

  return (
    <div className="storybook-container prompt-screen">
      <button
        onClick={() => setIsAppCodeModalOpen(true)}
        className="btn btn-tertiary top-right-btn"
        aria-label="Get app code"
        title="Get app code"
      >
        <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="16 18 22 12 16 6"></polyline><polyline points="8 6 2 12 8 18"></polyline></svg>
      </button>

      <h1 className="title">Gemini Storybook</h1>
      <p>Tell me what kind of story you'd like to create, and I'll bring it to life with pictures and sound!</p>
      <textarea
        className="prompt-input"
        rows={3}
        value={prompt}
        onChange={(e) => setPrompt(e.target.value)}
        placeholder="For example: A brave little astronaut who discovers a planet made of candy"
        aria-label="Story prompt input"
      />
      <div className="options-container">
        <div className="option-control">
          <label htmlFor="story-length">Pages:</label>
          <select id="story-length" value={storyLength} onChange={e => setStoryLength(Number(e.target.value))}>
            <option value="3">3</option>
            <option value="5">5</option>
            <option value="7">7</option>
            <option value="10">10</option>
            <option value="12">12</option>
            <option value="15">15</option>
            <option value="18">18</option>
          </select>
        </div>
        <div className="option-control">
          <label htmlFor="voice-select">Voice:</label>
          <select id="voice-select" value={voice} onChange={e => setVoice(e.target.value)}>
            <option value="Kore">Kore (Female)</option>
            <option value="Puck">Puck (Male)</option>
            <option value="Zephyr">Zephyr (Female)</option>
            <option value="Fenrir">Fenrir (Male)</option>
          </select>
        </div>
      </div>
      <div className="reference-images-container">
        <div className="image-uploader">
          <span className="uploader-label">Style Reference (Optional)</span>
          {styleImage ? (
            <div className="image-preview-wrapper">
              <img src={styleImage.dataUrl} alt="Style Preview" className="image-preview" />
              <button onClick={() => setStyleImage(null)} className="remove-image-btn" aria-label="Remove style image">&times;</button>
            </div>
          ) : (
            <label className="file-input-label">
              + Add Style
              <input type="file" accept="image/*" onChange={(e) => handleFileChange(e, setStyleImage)} />
            </label>
          )}
        </div>
        <div className="image-uploader">
          <span className="uploader-label">Character Reference (Optional)</span>
          {characterImage ? (
            <div className="image-preview-wrapper">
              <img src={characterImage.dataUrl} alt="Character Preview" className="image-preview" />
              <button onClick={() => setCharacterImage(null)} className="remove-image-btn" aria-label="Remove character image">&times;</button>
            </div>
          ) : (
            <label className="file-input-label">
              + Add Character
              <input type="file" accept="image/*" onChange={(e) => handleFileChange(e, setCharacterImage)} />
            </label>
          )}
        </div>
      </div>
      <button onClick={handleGenerateStory} disabled={!prompt.trim()} className="btn btn-primary">
        Make my story
      </button>
    </div>
  );
};
`,
  'src/components/StoryViewer.tsx': `import React, { useMemo, useEffect } from "react";
import { useStoryStore } from '../store/useStoryStore';

export const StoryViewer: React.FC = () => {
  const {
    storyPages, currentPage, animationClass, isAnimating, isStoryPlaying, playbackRate, setPlaybackRate,
    isBgmMuted, isDownloading, isCodeModalOpen, copyButtonText,
    storyTitle, handlePageTurn, toggleStoryPlayback, toggleBgm,
    handleDownload, resetState, setIsCodeModalOpen, setIsAppCodeModalOpen, handleCopyCode,
    playNarrationForCurrentPage, setupAndPlayBgm, backgroundAudioData
  } = useStoryStore();

  const goToPrevPage = () => handlePageTurn('prev');
  const goToNextPage = () => handlePageTurn('next');
  
  const storyDataJson = useMemo(() => JSON.stringify({
    title: storyTitle,
    pages: storyPages.map(p => ({
        text: p.text,
        imageUrl: p.imageUrl,
        audioData: p.audioData ? '...base64_data...' : null
    }))
  }, null, 2), [storyTitle, storyPages]);
  
  useEffect(() => {
    if (isStoryPlaying && !isAnimating) {
      // Small delay to allow page turn animation to settle
      const timeoutId = setTimeout(playNarrationForCurrentPage, 100);
      return () => clearTimeout(timeoutId);
    }
  }, [currentPage, isStoryPlaying, isAnimating, playNarrationForCurrentPage]);

  useEffect(() => {
    if (backgroundAudioData) {
      setupAndPlayBgm();
    }
  }, [backgroundAudioData, setupAndPlayBgm]);
  
  const currentPageData = storyPages[currentPage];
  const hasAudio = storyPages.every(p => p.audioData);
  const hasBgm = !!backgroundAudioData;

  if (!currentPageData) {
    return null; 
  }

  return (
    <div className="storybook-container story-view book-enter">
      <div className={\`book-wrapper \${animationClass}\`}>
        <div className="book">
          <div className="page left-page" onClick={goToPrevPage} role="button" aria-label="Go to previous page">
            {currentPageData.imageUrl ?
              <img src={currentPageData.imageUrl} alt={\`Illustration for page \${currentPage + 1}\`} className="page-image" /> :
              <div className="image-placeholder">{currentPageData.error ? '⚠️' : 'Painting...'}</div>
            }
          </div>
          <div className="book-spine"></div>
          <div className="page right-page" onClick={goToNextPage} role="button" aria-label="Go to next page">
            <p className="page-text">{currentPageData.text}</p>
            {currentPageData.error && <p className="page-error">Could not generate all assets for this page.</p>}
          </div>
        </div>
      </div>
      {currentPage > 0 && <button onClick={goToPrevPage} className="nav-btn prev-btn" aria-label="Previous Page" disabled={isAnimating}>&#10094;</button>}
      {currentPage < storyPages.length - 1 && <button onClick={goToNextPage} className="nav-btn next-btn" aria-label="Next Page" disabled={isAnimating}>&#10095;</button>}
      <div className="controls">
        <p className="page-indicator">Page {currentPage + 1} of {storyPages.length}</p>
        {hasAudio ? (
          <div className="audio-controls">
            {hasBgm && (
              <button onClick={toggleBgm} className="btn-tertiary" aria-label={isBgmMuted ? "Unmute BGM" : "Mute BGM"} title={isBgmMuted ? "Unmute BGM" : "Mute BGM"}>
                {isBgmMuted ? <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon><line x1="23" y1="9" x2="17" y2="15"></line><line x1="17" y1="9" x2="23" y2="15"></line></svg> : <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"></polygon><path d="M19.07 4.93a10 10 0 0 1 0 14.14M15.54 8.46a5 5 0 0 1 0 7.07"></path></svg>}
              </button>
            )}
            <button onClick={toggleStoryPlayback} aria-label={isStoryPlaying ? "Pause story" : "Play story"} className="play-pause-btn">{isStoryPlaying ? '❚❚' : '▶'}</button>
            <div className="playback-speed-control">
              <label htmlFor="speed-select">Speed:</label>
              <select id="speed-select" value={playbackRate} onChange={(e) => setPlaybackRate(parseFloat(e.target.value))} aria-label="Playback speed">
                <option value="0.75">0.75x</option><option value="1">Normal</option><option value="1.25">1.25x</option><option value="1.5">1.5x</option>
              </select>
            </div>
          </div>
        ) : <div />}
        <div className="action-buttons">
          <button onClick={() => setIsCodeModalOpen(true)} className="btn btn-tertiary" title="Get story code"><svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M15 21a1 1 0 0 1-1-1v-4a1 1 0 1 1 2 0v4a1 1 0 0 1-1 1zm-6 0a1 1 0 0 1-1-1v-4a1 1 0 1 1 2 0v4a1 1 0 0 1-1 1z" /><path d="M10 13a1 1 0 0 1-1.414.086l-4-4a1 1 0 1 1 1.414-1.414l4 4A1 1 0 0 1 10 13zm5 0a1 1 0 0 1-.707.293A1 1 0 0 1 14 13.207l4-4a1 1 0 1 1 1.414 1.414l-4 4a1 1 0 0 1-.707.293z" /></svg></button>
          <button onClick={() => setIsAppCodeModalOpen(true)} className="btn btn-tertiary" title="Get app code"><svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="16 18 22 12 16 6"></polyline><polyline points="8 6 2 12 8 18"></polyline></svg></button>
          <button onClick={handleDownload} className="btn btn-tertiary" disabled={isDownloading} title="Download story as PDF">{isDownloading ? <div className="mini-loader"></div> : <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="7 10 12 15 17 10" /><line x1="12" y1="15" x2="12" y2="3" /></svg>}</button>
          <button onClick={resetState} className="btn btn-secondary">Start Over</button>
        </div>
      </div>
      {isCodeModalOpen && (
        <div className="modal-overlay" onClick={() => setIsCodeModalOpen(false)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <div className="modal-header"><h2>Export Story Code</h2><button onClick={() => setIsCodeModalOpen(false)} className="close-modal-btn">&times;</button></div>
            <div className="modal-body"><p>You can use this JSON data to recreate your story's assets.</p><pre><code>{storyDataJson}</code></pre></div>
            <div className="modal-footer"><button onClick={handleCopyCode} className="btn btn-secondary">{copyButtonText}</button></div>
          </div>
        </div>
      )}
    </div>
  );
};
`,
  'src/components/AppCodeModal.tsx': `import React from 'react';
import { useStoryStore } from '../store/useStoryStore';
import { fileContents, TABS } from '../utils/sourceCode';

export const AppCodeModal: React.FC = () => {
  const { 
    activeCodeTab, setActiveCodeTab, appCodeCopyText, 
    handleCopyAppCode, setIsAppCodeModalOpen,
    handleDownloadCode, isDownloadingCode
  } = useStoryStore();

  return (
    <div className="modal-overlay" onClick={() => setIsAppCodeModalOpen(false)}>
        <div className="modal-content" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
                <h2>App Source Code</h2>
                <button onClick={() => setIsAppCodeModalOpen(false)} className="close-modal-btn">&times;</button>
            </div>
            <div className="modal-body">
                <div className="modal-tabs">
                    {TABS.map(tab => (
                      <button 
                        key={tab}
                        className={\`modal-tab \${activeCodeTab === tab ? 'active' : ''}\`} 
                        onClick={() => setActiveCodeTab(tab)}
                      >
                        {tab}
                      </button>
                    ))}
                </div>
                <pre><code>{fileContents[activeCodeTab as keyof typeof fileContents]}</code></pre>
            </div>
            <div className="modal-footer" style={{ justifyContent: 'space-between' }}>
                <button onClick={handleCopyAppCode} className="btn btn-secondary">{appCodeCopyText}</button>
                <button onClick={handleDownloadCode} className="btn btn-primary" disabled={isDownloadingCode}>
                  {isDownloadingCode ? 'Zipping...' : 'Download All Code'}
                </button>
            </div>
        </div>
    </div>
  );
};
`,
  'src/utils/audio.ts': `export const decode = (base64: string): Uint8Array => {
  const binaryString = atob(base64);
  const len = binaryString.length;
  const bytes = new Uint8Array(len);
  for (let i = 0; i < len; i++) {
      bytes[i] = binaryString.charCodeAt(i);
  }
  return bytes;
}

export async function decodeAudioData(data: Uint8Array, ctx: AudioContext, sampleRate: number, numChannels: number): Promise<AudioBuffer> {
  const dataInt16 = new Int16Array(data.buffer);
  const frameCount = dataInt16.length / numChannels;
  const buffer = ctx.createBuffer(numChannels, frameCount, sampleRate);
  for (let channel = 0; channel < numChannels; channel++) {
      const channelData = buffer.getChannelData(channel);
      for (let i = 0; i < frameCount; i++) {
          channelData[i] = dataInt16[i * numChannels + channel] / 32768.0;
      }
  }
  return buffer;
}
`,
};
// Self-reference to include this file in the download
fileContents['src/utils/sourceCode.ts'] = `export const TABS = ['index.js', 'src/main.tsx', 'index.html', 'index.css', 'api/generateStory.ts'];

export const fileContents: Record<string, string> = {
  /* ... All file contents are stringified here in the actual implementation ... */
};
`;