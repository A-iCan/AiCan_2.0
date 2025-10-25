// AiCan Rec — Popup Controller (MV3)
// Fixes: null listeners, aligns with popup.html button IDs,
// adds license activation flow + telemetry export, and guards against missing elements.

(() => {
  const LICENSE_VERIFY_URL = 'https://devage-api.vercel.app/api/verify-license';

  function $(id) {
    return document.getElementById(id);
  }

  function safeBind(el, evt, fn) {
    if (el) el.addEventListener(evt, fn);
  }

  async function getActiveTab() {
    // Fix: Use lastFocusedWindow to get browser window tab, not popup window
    const [tab] = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
    return tab;
  }

  function setLicenseStatus(valid, text) {
    const box = $('license-status');
    const span = $('license-text');
    if (!box || !span) return;
    box.classList.remove('valid', 'invalid');
    box.classList.add(valid ? 'valid' : 'invalid');
    span.textContent = text || (valid ? 'Activated' : 'Not activated');
  }

  async function showSections(forceShow) {
    const { licenseKey, devMode } = await chrome.storage.local.get(['licenseKey', 'devMode']);
    const hasLicenseOrDev = forceShow === true || !!licenseKey || devMode === true;
    const activate = $('activate-section');
    const usage = $('usage-section');
    if (activate) activate.style.display = hasLicenseOrDev ? 'none' : 'block';
    if (usage) usage.style.display = hasLicenseOrDev ? 'block' : 'none';
    return hasLicenseOrDev;
  }

  async function verifyAndStoreLicense(rawKey) {
    const licenseKey = (rawKey || '').trim();
    if (!licenseKey) {
      setLicenseStatus(false, 'Missing key');
      return { ok: false, message: 'Missing key' };
    }
    try {
      // Optional server-side verification (non-blocking for dev)
      const resp = await fetch(LICENSE_VERIFY_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ license_key: licenseKey })
      });
      const data = await resp.json().catch(() => ({}));
      const valid = data?.valid === true;

      await chrome.storage.local.set({ licenseKey });
      setLicenseStatus(valid, valid ? 'Valid (verified)' : 'Saved (not verified)');
      await showSections(true);
      return { ok: true, valid };
    } catch (e) {
      // Network failure: still save locally so user can proceed (dev-friendly)
      await chrome.storage.local.set({ licenseKey });
      setLicenseStatus(false, 'Saved (verification failed — offline?)');
      await showSections(true);
      return { ok: true, valid: false, error: e.message };
    }
  }

  async function sendPopupCommand(kind) {
    try {
      const tab = await getActiveTab();
      if (!tab?.id) {
        alert('No active tab detected');
        return;
      }
      const res = await chrome.runtime.sendMessage({ type: kind });
      if (res?.ok === false && res?.error) alert(res.error);
    } catch (e) {
      console.error('[Popup] sendPopupCommand error:', e);
      alert(String(e?.message || e));
    }
  }

  function downloadJSON(filename, obj) {
    const blob = new Blob([JSON.stringify(obj, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = filename; a.click();
    setTimeout(() => URL.revokeObjectURL(url), 500);
  }

  document.addEventListener('DOMContentLoaded', async () => {
    console.log('[AiCan Popup] DOM loaded, initializing...');
    
    // Elements present in popup.html
    const activateBtn = $('activate-btn');
    const devEnableBtn = $('dev-enable-btn');
    const licenseInput = $('license-key-input');
    const testBtn = $('test-btn');      // used as "Start"
    const stopBtn = $('stop-btn');      // Stop button
    const devToggle = $('dev-toggle');
    const exportBtn = $('export-btn');
    const supportLink = $('support-link');
    const detectedTabTitle = $('detected-tab-title');

    // Detect and display current tab immediately
    const currentTab = await getActiveTab();
    if (currentTab && detectedTabTitle) {
      const tabTitle = currentTab.title || currentTab.url || 'Unknown';
      detectedTabTitle.textContent = tabTitle.substring(0, 40) + (tabTitle.length > 40 ? '...' : '');
      console.log('[AiCan Popup] Detected tab:', tabTitle);
    }

    // Check if buttons exist
    if (!testBtn) {
      console.error('[AiCan Popup] test-btn not found in DOM');
    }
    if (!stopBtn) {
      console.error('[AiCan Popup] stop-btn not found in DOM');
    }

    // Initial state (hash #activate forces activation view on first install)
    const { licenseKey, devMode } = await chrome.storage.local.get(['licenseKey', 'devMode']);
    const forceActivate = location.hash === '#activate';
    const hasLicense = !!licenseKey;
    const hasDev = devMode === true;
    const hasLicenseOrDev = (!forceActivate) && (hasLicense || hasDev);
    
    if (hasDev && !hasLicense) {
      setLicenseStatus(true, 'Dev Mode');
    } else {
      setLicenseStatus(hasLicense, hasLicense ? 'Saved' : 'Not activated');
    }
    await showSections(hasLicenseOrDev);
    if (devToggle) devToggle.checked = hasDev === true;

    // Bind actions
    safeBind(activateBtn, 'click', async () => {
      const raw = licenseInput?.value || '';
      const result = await verifyAndStoreLicense(raw);
      if (result.ok) {
        console.log('[AiCan Popup] License activated');
      }
    });

    // Enable Dev Mode from Activate view
    safeBind(devEnableBtn, 'click', async () => {
      await chrome.storage.local.set({ devMode: true });
      setLicenseStatus(true, 'Dev Mode');
      await showSections(true);
    });

    // Toggle Dev Mode from Usage view
    safeBind(devToggle, 'change', async (e) => {
      const enabled = !!e.target.checked;
      await chrome.storage.local.set({ devMode: enabled });
      if (enabled) {
        const { licenseKey } = await chrome.storage.local.get(['licenseKey']);
        if (!licenseKey) setLicenseStatus(true, 'Dev Mode');
        await showSections(true);
      } else {
        const { licenseKey } = await chrome.storage.local.get(['licenseKey']);
        setLicenseStatus(!!licenseKey, licenseKey ? 'Saved' : 'Not activated');
        await showSections(false);
      }
    });

    safeBind(testBtn, 'click', async () => {
      console.log('[AiCan Popup] Start button clicked');
      await sendPopupCommand('POPUP_START');
    });

    safeBind(stopBtn, 'click', async () => {
      console.log('[AiCan Popup] Stop button clicked');
      await sendPopupCommand('POPUP_STOP');
    });

    safeBind(exportBtn, 'click', async () => {
      const { telemetry = [] } = await chrome.storage.local.get(['telemetry']);
      downloadJSON(`aican-telemetry-${Date.now()}.json`, telemetry);
      console.log('[AiCan Popup] Telemetry exported');
    });

    safeBind(supportLink, 'click', (e) => {
      e.preventDefault();
      chrome.tabs.create({ url: 'mailto:theanhbach@gmail.com?subject=AiCan%20Rec%20Support' });
    });

    console.log('[AiCan Popup] Initialization complete');
  });
})();
