async function getActiveTabId() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  return tab?.id;
}

document.getElementById('start').addEventListener('click', async () => {
  try {
    const tabId = await getActiveTabId();
    if (!tabId) return alert('No active tab');
    chrome.runtime.sendMessage({ type: 'START_RECORDING', tabId }, (res) => {
      if (!res?.ok) alert('Failed to start: ' + (res?.error || 'unknown'));
      window.close();
    });
  } catch (e) {
    alert(String(e));
  }
});

document.getElementById('stop').addEventListener('click', () => {
  chrome.runtime.sendMessage({ type: 'STOP_RECORDING' }, (res) => {
    if (!res?.ok) alert('Failed to stop: ' + (res?.error || 'unknown'));
  });
});
