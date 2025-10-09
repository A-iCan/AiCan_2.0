#!/usr/bin/env python3
"""MCP Proxy Logger - Routes CD activity to P2"""
import sys, json, time
from http.server import HTTPServer, BaseHTTPRequestHandler
import requests
from urllib.parse import urljoin

UPSTREAM = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:9001'
LOGFILE = sys.argv[2] if len(sys.argv) > 2 else '/tmp/mcp_proxy.log'

def log(msg):
    ts = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    line = f'[{ts}] {msg}\n'
    with open(LOGFILE, 'a') as f:
        f.write(line)
    print(line.rstrip())  # Also stdout for P2

class ProxyHandler(BaseHTTPRequestHandler):
    def forward(self):
        path = self.path
        upstream_url = urljoin(UPSTREAM, path.lstrip('/'))
        content_len = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_len) if content_len > 0 else b''
        
        # Log request
        try:
            jb = json.loads(body) if body else {}
            log(f'REQ → {self.command} {path} | {json.dumps(jb)}')
        except:
            log(f'REQ → {self.command} {path} | {body[:200]}')
        
        # Forward to real MCP
        try:
            resp = requests.request(
                self.command, upstream_url,
                headers=dict(self.headers), data=body,
                timeout=30
            )
            
            # Send response back to CD
            self.send_response(resp.status_code)
            for h, v in resp.headers.items():
                if h.lower() != 'transfer-encoding':
                    self.send_header(h, v)
            self.end_headers()
            self.wfile.write(resp.content)
            
            # Log response
            try:
                jr = resp.json()
                log(f'RESP ← {path} {resp.status_code} | {json.dumps(jr)[:200]}')
            except:
                log(f'RESP ← {path} {resp.status_code} | {resp.text[:200]}')
        except Exception as e:
            log(f'ERROR: {e}')
            self.send_error(502, f'Proxy error: {e}')
    
    def do_POST(self): self.forward()
    def do_GET(self): self.forward()
    def log_message(self, format, *args): pass  # Suppress default logs

if __name__ == '__main__':
    port = 9000
    log(f'MCP Proxy starting: 0.0.0.0:{port} → {UPSTREAM}')
    log(f'Logs: {LOGFILE}')
    HTTPServer(('0.0.0.0', port), ProxyHandler).serve_forever()
