export default function handler(req, res) {
  const sessionId = req.query.session_id || 'N/A';
  
  const html = `<!DOCTYPE html>
<html><head><title>Purchase Complete - AiCan Fly</title></head>
<body style="font-family: system-ui; padding: 2rem; max-width: 500px; margin: 0 auto;">
<h1>🎉 Purchase Complete!</h1>
<p><strong>Session ID:</strong> ${sessionId}</p>
<p>Thank you for your purchase! We'll email you access details shortly.</p>
<p><a href="/" style="color: #0070f3; text-decoration: none;">← Back to Home</a></p>
</body></html>`;

  res.setHeader('Content-Type', 'text/html');
  res.status(200).send(html);
}