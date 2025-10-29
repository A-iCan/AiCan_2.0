const DEFAULT_BACKEND = "https://ai-can-read.vercel.app/api/pipeline";

chrome.runtime.onInstalled.addListener(() => console.log("[AiCan] SW ready"));

chrome.tabs.onUpdated.addListener((tabId, info, tab) => {
  if (info.status !== "complete" || !tab.url) return;
  if (/^https:\/\/gemini\.google\.com\/share\//.test(tab.url)) {
    chrome.tabs.sendMessage(tabId, { type: "AICAN_STORY_READY?" }, (resp) => {
      if (resp && resp.ready) kick(tabId, tab.url);
    });
  }
});

chrome.action.onClicked.addListener(async (tab) => {
  if (tab && tab.url && /^https:\/\/gemini\.google\.com\/share\//.test(tab.url)) {
    kick(tab.id, tab.url);
  }
});

async function kick(tabId, sourceUrl) {
  const { BACKEND_URL } = await chrome.storage.sync.get({ BACKEND_URL: DEFAULT_BACKEND });
  notify("AiCan: Publishing…", "We're rendering and uploading your story.");
  try {
    const r = await fetch(BACKEND_URL, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ sourceUrl })
    });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);
    notify("AiCan: Done ✅", data.videoId ? `YouTube ID: ${data.videoId}` : "Uploaded.");
  } catch (e) {
    notify("AiCan: Failed ❌", String(e.message || e));
  }
}

function notify(title, message) {
  chrome.notifications.create({
    type: "basic",
    iconUrl: "icon128.png",
    title, message
  });
}
