import { AgentResult, Task } from '../core/types.js';

export type SuiteSpec = { 
  name: string; 
  command: string; 
  timeoutMs?: number; 
};

function toJUnit(name: string, ok: boolean, stdout: string, err?: string) { 
  const esc = (s: string = '') => s.replace(/[&<>]/g, c => ({ 
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;' 
  } as any)[c]); 
  
  return `<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="${esc(name)}" tests="1" failures="${ok ? 0 : 1}">
<testcase classname="devage" name="${esc(name)}">${ok ? '' : `<failure message="${esc(err || 'failed')}">${esc(stdout).slice(0, 5000)}</failure>`}</testcase>
</testsuite>`; 
}

export async function runSuite(s: SuiteSpec) { 
  const { execa } = await import('execa'); 
  
  try {
    const cp = execa({ shell: true })`${s.command}`; 
    const timeout = setTimeout(() => cp.kill('SIGTERM', { forceKillAfterTimeout: 2000 }), s.timeoutMs ?? 120000); 
    const { stdout } = await cp; 
    clearTimeout(timeout); 
    
    return { 
      ok: true, 
      data: { 
        name: s.name, 
        stdout, 
        junit: toJUnit(s.name, true, stdout) 
      } 
    }; 
  } catch (e: any) { 
    const err = e?.shortMessage || e?.message || String(e); 
    const stdout = e?.stdout || ''; 
    
    return { 
      ok: false, 
      error: err, 
      data: { 
        name: s.name, 
        junit: toJUnit(s.name, false, stdout, err) 
      } 
    }; 
  } 
}

export async function TestingAgent(_task: Task): Promise<AgentResult> { 
  const suites = [ 
    { name: 'fly:unit', command: 'pnpm --filter aican-fly test' }, 
    { name: 'devage:unit', command: 'pnpm --filter @devage/core test' } 
  ]; 
  
  const fs = await import('node:fs'); 
  const out = [] as any[]; 
  
  for (const s of suites) { 
    const r = await runSuite(s); 
    out.push(r); 
    
    if (r.data?.junit) {
      fs.writeFileSync(`junit-${s.name}.xml`, r.data.junit); 
    }
  } 
  
  fs.writeFileSync('test-report.json', JSON.stringify(out, null, 2)); 
  
  return { 
    ok: out.every(r => r.ok), 
    data: out 
  }; 
}