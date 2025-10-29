// popup.js — wires UI to background + content automation

const $ = (s)=> document.querySelector(s);
const btnStart = $('#start');
const btnStop  = $('#stop');
const statusEl = $('#status');

async function getActiveTabId() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  return tab?.id;
}

function setStatus(s) { statusEl.textContent = s; }

btnStart.addEventListener('click', async () => {
  const tabId = await getActiveTabId();
  if (!tabId) return;

  setStatus('Attaching & starting capture…');
  await chrome.tabs.sendMessage(tabId, { type: 'CONTENT_DRIVE', pagesMax: Number($('#pages').value||24), perPageWaitMs: Number($('#wait').value||6000) }).catch(()=>{});
  const res = await chrome.runtime.sendMessage({ type: 'RECON_START' }).catch(()=>null);
  setStatus(res?.ok ? 'Capturing (network bodies)…' : 'Failed to start.');
});

btnStop.addEventListener('click', async () => {
  const tabId = await getActiveTabId();
  if (!tabId) return;
  setStatus('Finalizing & building ZIP…');
  const res = await chrome.runtime.sendMessage({ type: 'RECON_STOP' }).catch(()=>null);
  setStatus(res?.ok ? 'Done. ZIP should download.' : (res?.error || 'Failed.'));
});

(async function init() {
  const res = await chrome.runtime.sendMessage({ type: 'RECON_STATUS' }).catch(()=>null);
  if (res?.running) setStatus('Capturing…');
})();

