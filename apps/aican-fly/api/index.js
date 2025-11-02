export default function handler(req, res) {
  const html = `<!DOCTYPE html>
<html><head><title>AiCan Fly - Buy Now</title></head>
<body style="font-family: system-ui; padding: 2rem; max-width: 500px; margin: 0 auto;">
<h1>AiCan Fly Launch Pass</h1>
<p>$50 one-time payment</p>
<button id="buyBtn" style="padding: 0.8rem 1.2rem; font-size: 16px; background: #0070f3; color: white; border: none; border-radius: 4px; cursor: pointer; width: 100%;">
  Purchase Now
</button>
<p id="status" style="margin-top: 1rem; color: #666;"></p>
<p style="margin-top: 2rem;"><a href="/api/health" style="color: #0070f3;">Check API Health</a></p>
<script>
document.getElementById('buyBtn').onclick = async function() {
  const btn = this;
  const status = document.getElementById('status');
  btn.disabled = true;
  btn.textContent = 'Processing...';
  btn.style.background = '#ccc';
  status.textContent = '';
  
  try {
    const response = await fetch('/api/checkout', { method: 'POST' });
    const data = await response.json();
    
    if (data.ok && data.url) {
      status.textContent = 'Redirecting to Stripe...';
      window.location.href = data.url;
    } else {
      throw new Error(data.error || 'Checkout failed');
    }
  } catch (error) {
    status.textContent = 'Error: ' + error.message;
    status.style.color = '#e00';
    btn.disabled = false;
    btn.textContent = 'Purchase Now';
    btn.style.background = '#0070f3';
  }
};
</script>
</body></html>`;

  res.setHeader('Content-Type', 'text/html');
  res.status(200).send(html);
}