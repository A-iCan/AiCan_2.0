(function () {
  function showOverlay(msg) {
    const el = document.createElement('pre');
    el.style.cssText = 'position:fixed;inset:0;z-index:99999;background:#111;color:#f66;margin:0;padding:16px;font:14px/1.4 ui-monospace,monospace;white-space:pre-wrap;overflow:auto';
    el.textContent = '[Runtime Error]\n\n' + msg;
    document.body.appendChild(el);
  }
  window.addEventListener('error', e => showOverlay(e.message + '\n' + (e.error && e.error.stack || '')));
  window.addEventListener('unhandledrejection', e => showOverlay('Promise rejection: ' + (e.reason && (e.reason.stack || e.reason) || 'unknown')));
})();
