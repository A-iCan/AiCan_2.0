export async function withRetry<T>(
  task:()=>Promise<T>,
  opts={ retries:3, baseMs:250 }
): Promise<T> {
  let attempt = 0, lastErr:any;
  while (attempt <= opts.retries) {
    try { return await task(); }
    catch (e) {
      lastErr = e; 
      const backoff = opts.baseMs * Math.pow(2, attempt);
      await new Promise(r=>setTimeout(r, backoff));
      attempt++;
    }
  }
  throw lastErr ?? new Error('retry_failed');
}

export async function fetchWithTimeout(
  url:string, init:RequestInit={}, timeoutMs=7000
){
  const ctrl = new AbortController();
  const t = setTimeout(()=>ctrl.abort(), timeoutMs);
  try { return await fetch(url, { ...init, signal: ctrl.signal }); }
  finally { clearTimeout(t); }
}