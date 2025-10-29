function storyReady() {
  const title = document.querySelector('[data-qa="share-title"], h1, [role="heading"]');
  const slides = [...document.querySelectorAll("img, audio, video")];
  return !!title && slides.length >= 3;
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg.type === "AICAN_STORY_READY?") sendResponse({ ready: storyReady() });
});

(function injectHint() {
  if (!storyReady()) return;
  const b = document.createElement("div");
  b.textContent = "🎬 AiCan: Story Ready (auto publishing)";
  Object.assign(b.style, {
    position:"fixed", right:"12px", bottom:"12px", zIndex:"999999",
    background:"#111", color:"#fff", padding:"8px 12px", borderRadius:"8px",
    fontFamily:"system-ui", fontSize:"12px", opacity:"0.9"
  });
  b.onclick = () => chrome.runtime.sendMessage({ type:"AICAN_MANUAL_TRIGGER" });
  document.body.appendChild(b);
  setTimeout(()=> b.remove(), 8000);
})();
