import html2canvas from 'html2canvas';
import jsPDF from 'jspdf';
import JSZip from 'jszip';
import { create } from 'zustand';
import { decode, decodeAudioData } from '../utils/audio';
import { fileContents, TABS } from '../utils/sourceCode';

type ImageState = { dataUrl: string; mimeType: string; } | null;

interface StoryState {
  // NEW: Manifest support
  manifest: any | null;
  isLoadingUrl: boolean;
  urlError?: string;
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
  loadFromUrl: (url: string) => Promise<void>;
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
  // NEW: Manifest state
  manifest: null,
  isLoadingUrl: false,
  urlError: undefined,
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
  activeCodeTab: (TABS && TABS.length > 0) ? TABS[0] : 'index.js',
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
      // 1) TEXT: Call existing API to generate story text
      // exp-031: Add 60-second timeout to prevent app hang
      const abortController = new AbortController();
      const timeoutId = setTimeout(() => abortController.abort(), 60000);
      
      const response = await fetch('/api/generateStory', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt, storyLength, voice, styleImage, characterImage }),
        signal: abortController.signal,
      });
      
      clearTimeout(timeoutId);

      // Don't assume JSON – check first
      const body = await response.text();
      if (!response.ok) {
        throw new Error(`API ${response.status}: ${body.slice(0,200)}`);
      }
      
      let data;
      try {
        data = JSON.parse(body);
      } catch {
        throw new Error(`Non-JSON response from API: ${body.slice(0,200)}`);
      }

      // AiDSM exp-028: Use REAL AI generation instead of placeholders
      // Restore original prototype behavior: AI images + TTS narration
      console.log('🎨 [CU2 exp-028] Starting AI generation for', data.pages?.length, 'pages...');
      set({ loadingMessage: "Creating illustrations and narration with AI..." });
      
      const { generatePageAssets } = await import('../utils/assetGenerator');
      const aiEnrichedPages = await Promise.all(
        (data.pages || []).map(async (p: any, idx: number) => {
          console.log(`  [${idx + 1}/${data.pages.length}] Generating AI assets...`);
          const startTime = Date.now();
          const assets = await generatePageAssets(p.text, voice, { styleImage, characterImage });
          const duration = Date.now() - startTime;
          console.log(`  [${idx + 1}/${data.pages.length}] Complete (${duration}ms) - Image: ${assets.imageUrl ? '✅' : '❌'}, Audio: ${assets.audioData ? '✅' : '❌'}`);
          return {
            text: p.text,
            imageUrl: assets.imageUrl || p.imageUrl,
            audioData: assets.audioData || p.audioData
          };
        })
      );
      
      console.log('✅ [CU2 exp-028] AI generation complete');
      
      // Normalize to manifest format
      const { normalizeToOpenStoryManifest } = await import('../utils/manifestNormalize');
      const normalizedManifest = normalizeToOpenStoryManifest({
        title: data.title,
        pages: aiEnrichedPages,
        meta: { source: 'generate', prompt, aiGenerated: true }
      });

      // 2) UPDATE STATE: Set manifest (viewer will use this)
      set({
        isLoading: false,
        manifest: normalizedManifest,
        storyTitle: normalizedManifest.title || '',
        storyPages: (normalizedManifest.slides || []).map(s => ({
          text: s.caption || '',
          imageUrl: s.image || null,
          audioData: s.audio || null
        })),
        backgroundAudioData: data.backgroundAudioData,
      });

      console.log('✅ Story normalized with guaranteed assets (SVG + WAV)');

      if (data.backgroundAudioData) {
          get().setupAndPlayBgm();
      }

    } catch (error: any) {
      console.error("Story generation failed:", error);
      
      // exp-031: Improved error messaging
      let userMessage = 'Oops! Something went wrong while creating your story.';
      
      if (error.name === 'AbortError') {
        userMessage = 'The story generation took too long and was cancelled. Please try again with a shorter story or simpler prompt.';
      } else if (error.message?.includes('429') || error.message?.includes('rate limit')) {
        userMessage = 'Too many requests! Please wait a minute and try again.';
      } else {
        userMessage = `Oops! Something went wrong while creating your story. Error: ${error.message}`;
      }
      
      alert(userMessage);
      set({ isLoading: false });
      get().resetState();
    }
  },
  
  loadFromUrl: async (url: string) => {
    set({ isLoadingUrl: true, urlError: undefined });
    try {
      const { extractToManifest } = await import('../utils/assetGenerator');
      const manifest = await extractToManifest(url);
      console.log('Manifest loaded:', manifest);
      set({ manifest, isLoadingUrl: false });
    } catch (e: any) {
      console.error('Failed to load from URL:', e);
      set({ urlError: String(e?.message || e), isLoadingUrl: false });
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

    // CD FIX: Guard against undefined storyPages
    if (!storyPages || storyPages.length === 0) {
      console.warn('[AiCan Read] No story pages to download');
      alert('No story to download. Please generate a story first.');
      set({ isDownloading: false });
      return;
    }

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
        
        const pageHtml = `
          <div style="width: 900px; height: 650px; display: flex; font-family: 'Nunito', sans-serif; background: #fff;">
            <div style="width: 50%; height: 100%; padding: 32px; display: flex; justify-content: center; align-items: center; box-sizing: border-box;">
              ${pageData.imageUrl ? 
                `<img src="${pageData.imageUrl}" style="max-width: 100%; max-height: 100%; object-fit: contain;" />` :
                `<div style="width: 100%; height: 100%; background: #f0f0f0; display: flex; justify-content: center; align-items: center; color: #ccc; font-size: 2rem;">Image not available</div>`
              }
            </div>
            <div style="width: 50%; height: 100%; padding: 32px; text-align: left; font-size: 1.2rem; line-height: 1.7; color: #5d5d5d; box-sizing: border-box; display: flex; align-items: center;">
              <p>${pageData.text}</p>
            </div>
          </div>
        `;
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
      pdf.save(`${storyTitle.replace(/ /g, '_') || 'storybook'}.pdf`);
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

    // CD FIX: Guard against undefined storyPages
    if (!storyPages || storyPages.length === 0) {
      console.warn('[AiCan Read] No story pages to turn');
      return;
    }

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
    
    // CD FIX: Guard against undefined storyPages
    if (!storyPages || storyPages.length === 0) {
      console.warn('[AiCan Read] No story pages to play');
      return;
    }
    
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

// Expose store to window for debugging and automated testing
if (typeof window !== 'undefined') {
  (window as any).useStoryStore = useStoryStore;
}