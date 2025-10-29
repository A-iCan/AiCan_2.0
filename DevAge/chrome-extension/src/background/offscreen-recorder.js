/**
 * Offscreen Recorder
 * 
 * This handles the actual MediaRecorder in an offscreen context
 * because MediaStreams from tabCapture can only be used in the
 * background/offscreen context, not in content scripts.
 */

console.log('[AiCan Offscreen Recorder] Loaded');

let mediaRecorder = null;
let recordedChunks = [];

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  console.log('[AiCan Offscreen Recorder] Received message:', message.type);
  
  if (message.type === 'START_RECORDING_WITH_STREAM') {
    // This message would contain the stream, but streams can't be transferred!
    // So this approach won't work either.
    // We need to call getDisplayMedia FROM THIS offscreen context instead.
    console.error('[AiCan Offscreen Recorder] ERROR: Cannot receive stream via messaging!');
    sendResponse({ ok: false, error: 'Streams cannot be transferred' });
    return;
  }
  
  if (message.type === 'START_RECORDING_GETDISPLAYMEDIA') {
    // Call getDisplayMedia from this offscreen context
    startRecordingWithGetDisplayMedia()
      .then(() => {
        sendResponse({ ok: true });
      })
      .catch((err) => {
        console.error('[AiCan Offscreen Recorder] Recording failed:', err);
        sendResponse({ ok: false, error: err.message });
      });
    return true; // Keep channel open
  }
  
  if (message.type === 'STOP_RECORDING') {
    stopRecording()
      .then((blob) => {
        // Convert blob to base64 for transfer
        const reader = new FileReader();
        reader.onloadend = () => {
          const base64 = reader.result.split(',')[1];
          sendResponse({ ok: true, videoData: base64, size: blob.size });
        };
        reader.readAsDataURL(blob);
      })
      .catch((err) => {
        console.error('[AiCan Offscreen Recorder] Stop failed:', err);
        sendResponse({ ok: false, error: err.message });
      });
    return true; // Keep channel open
  }
});

async function startRecordingWithGetDisplayMedia() {
  try {
    console.log('[AiCan Offscreen Recorder] Calling getDisplayMedia...');
    
    const stream = await navigator.mediaDevices.getDisplayMedia({
      video: {
        displaySurface: 'browser',
        preferCurrentTab: true  // More likely to work from offscreen than content script
      },
      audio: {
        selfBrowserSurface: 'include'
      },
      preferCurrentTab: true  // Chrome 109+
    });
    
    console.log('[AiCan Offscreen Recorder] Stream obtained, creating MediaRecorder...');
    
    recordedChunks = [];
    mediaRecorder = new MediaRecorder(stream, { mimeType: 'video/webm;codecs=vp9' });
    
    mediaRecorder.ondataavailable = (event) => {
      if (event.data && event.data.size > 0) {
        recordedChunks.push(event.data);
        console.log('[AiCan Offscreen Recorder] Chunk recorded:', event.data.size, 'bytes');
      }
    };
    
    mediaRecorder.onstart = () => {
      console.log('[AiCan Offscreen Recorder] Recording started');
    };
    
    mediaRecorder.onstop = () => {
      console.log('[AiCan Offscreen Recorder] Recording stopped');
      stream.getTracks().forEach(track => track.stop());
    };
    
    mediaRecorder.onerror = (event) => {
      console.error('[AiCan Offscreen Recorder] MediaRecorder error:', event.error);
    };
    
    mediaRecorder.start(1000); // Capture in 1s chunks
    console.log('[AiCan Offscreen Recorder] MediaRecorder.start() called');
    
  } catch (err) {
    console.error('[AiCan Offscreen Recorder] Failed to start recording:', err);
    throw err;
  }
}

async function stopRecording() {
  return new Promise((resolve, reject) => {
    if (!mediaRecorder || mediaRecorder.state === 'inactive') {
      reject(new Error('No active recording'));
      return;
    }
    
    mediaRecorder.onstop = () => {
      console.log('[AiCan Offscreen Recorder] Creating blob from', recordedChunks.length, 'chunks');
      const blob = new Blob(recordedChunks, { type: 'video/webm' });
      resolve(blob);
    };
    
    mediaRecorder.stop();
  });
}

