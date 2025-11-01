// popup.js - v2.0 (Enhanced UI and settings)

const $ = (sel) => document.querySelector(sel);

// Elements
const statusEl = $('#status');
const startBtn = $('#start');
const stopBtn = $('#stop');
const assetsCountEl = $('#assetsCount');
const durationEl = $('#duration');

const settingsToggle = $('#settingsToggle');
const settingsEl = $('#settings');
const autoModeInput = $('#autoMode');
const backendUrlInput = $('#backendUrl');
const pagesMaxInput = $('#pagesMax');
const perPageWaitMsInput = $('#perPageWaitMs');
const saveSettingsBtn = $('#saveSettings');

let startTime = null;
let updateInterval = null;

// ========================================
// HELPER FUNCTIONS
// ========================================

async function getActiveTabId() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  return tab?.id;
}

function setStatus(text, type = 'idle') {
  statusEl.textContent = text;
  statusEl.className = `status ${type}`;
}

function updateDuration() {
  if (startTime) {
    const elapsed = Math.floor((Date.now() - startTime) / 1000);
    const mins = Math.floor(elapsed / 60);
    const secs = elapsed % 60;
    durationEl.textContent = `${mins}:${String(secs).padStart(2, '0')}`;
  }
}

// ========================================
// STATUS UPDATES
// ========================================

async function updateStatus() {
  try {
    const tabId = await getActiveTabId();
    if (!tabId) return;
    
    const response = await chrome.runtime.sendMessage({
      type: 'RECON_STATUS',
      tabId: tabId  // Explicitly pass tab ID
    }).catch(() => null);
    
    if (response?.running) {
      setStatus('Capturing assets...', 'active');
      assetsCountEl.textContent = response.assetsCount || 0;
      
      if (!startTime) {
        startTime = new Date(response.startedAt || Date.now());
        updateInterval = setInterval(updateDuration, 1000);
      }
      
      startBtn.disabled = true;
      stopBtn.disabled = false;
    } else {
      if (startTime) {
        setStatus('Capture complete!', 'success');
      }
      startBtn.disabled = false;
      stopBtn.disabled = true;
    }
  } catch (err) {
    console.error('Status update failed:', err);
  }
}

// ========================================
// BUTTON HANDLERS
// ========================================

startBtn.addEventListener('click', async () => {
  try {
    const tabId = await getActiveTabId();
    if (!tabId) {
      setStatus('No active tab found', 'error');
      return;
    }
    
    setStatus('Starting capture...', 'active');
    startBtn.disabled = true;
    
    startTime = Date.now();
    updateInterval = setInterval(updateDuration, 1000);
    
    const response = await chrome.runtime.sendMessage({
      type: 'RECON_START',
      tabId: tabId  // Explicitly pass tab ID
    });
    
    if (response?.ok) {
      setStatus('Capturing assets...', 'active');
      stopBtn.disabled = false;
    } else {
      setStatus(`Error: ${response?.error || 'Unknown'}`, 'error');
      startBtn.disabled = false;
      clearInterval(updateInterval);
      startTime = null;
    }
  } catch (err) {
    console.error('Start failed:', err);
    setStatus(`Error: ${err.message}`, 'error');
    startBtn.disabled = false;
    clearInterval(updateInterval);
    startTime = null;
  }
});

stopBtn.addEventListener('click', async () => {
  try {
    const tabId = await getActiveTabId();
    if (!tabId) {
      setStatus('No active tab found', 'error');
      return;
    }
    
    setStatus('Stopping and exporting...', 'active');
    stopBtn.disabled = true;
    
    // Get settings for upload
    const { backendUrl } = await chrome.storage.sync.get('backendUrl');
    
    const response = await chrome.runtime.sendMessage({
      type: 'RECON_STOP',
      tabId: tabId,  // Explicitly pass tab ID
      upload: !!backendUrl
    });
    
    clearInterval(updateInterval);
    
    if (response?.ok) {
      if (response.youtube) {
        setStatus('✅ Uploaded to YouTube!', 'success');
      } else if (response.video) {
        setStatus('✅ Video rendered!', 'success');
      } else {
        setStatus('✅ ZIP downloaded!', 'success');
      }
    } else {
      setStatus(`Error: ${response?.error || 'Unknown'}`, 'error');
    }
    
    startBtn.disabled = false;
    startTime = null;
    durationEl.textContent = '--';
    
  } catch (err) {
    console.error('Stop failed:', err);
    setStatus(`Error: ${err.message}`, 'error');
    stopBtn.disabled = false;
  }
});

// ========================================
// SETTINGS
// ========================================

settingsToggle.addEventListener('click', () => {
  settingsEl.classList.toggle('visible');
});

// Load settings
(async function loadSettings() {
  try {
    const settings = await chrome.storage.sync.get([
      'autoMode',
      'backendUrl',
      'pagesMax',
      'perPageWaitMs'
    ]);
    
    autoModeInput.checked = settings.autoMode || false;
    backendUrlInput.value = settings.backendUrl || '';
    pagesMaxInput.value = settings.pagesMax || 48;
    perPageWaitMsInput.value = settings.perPageWaitMs || 5500;
  } catch (err) {
    console.error('Failed to load settings:', err);
  }
})();

// Save settings
saveSettingsBtn.addEventListener('click', async () => {
  try {
    const settings = {
      autoMode: autoModeInput.checked,
      backendUrl: backendUrlInput.value.trim(),
      pagesMax: parseInt(pagesMaxInput.value) || 48,
      perPageWaitMs: parseInt(perPageWaitMsInput.value) || 5500
    };
    
    await chrome.storage.sync.set(settings);
    
    // Visual feedback
    const originalText = saveSettingsBtn.textContent;
    saveSettingsBtn.textContent = '✅ Saved!';
    setTimeout(() => {
      saveSettingsBtn.textContent = originalText;
    }, 2000);
    
    console.log('Settings saved:', settings);
  } catch (err) {
    console.error('Failed to save settings:', err);
    alert('Failed to save settings: ' + err.message);
  }
});

// ========================================
// INITIALIZATION
// ========================================

// Update status on load
updateStatus();

// Poll status every 2 seconds
setInterval(updateStatus, 2000);

console.log('✅ Popup v2.5-pro loaded');

