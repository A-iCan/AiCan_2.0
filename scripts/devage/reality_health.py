#!/usr/bin/env python3
import os, json, subprocess, time
ROOT=os.path.expanduser("~/AiCan_2.0")
STATE=os.path.expanduser("~/.devage/state")
STATUS_FILE=os.environ.get("STATUS_FILE", os.path.join(STATE, "truth_status.json"))
SERVICES_FILE=os.environ.get("SERVICES_FILE", os.path.join(ROOT, "scripts/devage/services.json"))

def sh(cmd):
    return subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

def list_listening():
    out=sh("lsof -nP -iTCP -sTCP:LISTEN | awk 'NR>1{print $9}'").stdout.strip().splitlines()
    ports=set()
    for line in out:
        try:
            p=int(line.rsplit(':',1)[1])
            ports.add(p)
        except Exception:
            pass
    return sorted(ports)

def cpu_mem():
    # macOS: use top -l 1 and vm_stat
    cpu_line=sh("top -l 1 -n 0 | grep 'CPU usage' | head -1").stdout
    mem_lines=sh("vm_stat").stdout
    cpu_pct=None
    try:
        # e.g., CPU usage: 7.66% user, 6.18% sys, 86.14% idle
        parts=[p.strip() for p in cpu_line.split(',')]
        user=float(parts[0].split(':')[1].replace('%',''))
        sys=float(parts[1].split('%')[0])
        cpu_pct=user+sys
    except Exception:
        cpu_pct=None
    # memory percent approx
    page_size=4096
    free=inactive=specfree=0
    for ln in mem_lines.splitlines():
        if 'Pages free' in ln: free=int(ln.split(':')[1].strip().replace('.',''))
        if 'Pages inactive' in ln: inactive=int(ln.split(':')[1].strip().replace('.',''))
        if 'Pages speculative' in ln: specfree=int(ln.split(':')[1].strip().replace('.',''))
    # total pages approximation
    total=sh("sysctl -n hw.memsize").stdout.strip()
    try:
        total_bytes=int(total)
        free_bytes=(free+inactive+specfree)*page_size
        mem_pct= round(100.0*(1.0 - (free_bytes/max(total_bytes,1))),2)
    except Exception:
        mem_pct=None
    return cpu_pct, mem_pct

def python_procs():
    out=sh("ps aux | grep -E 'python(3)?' | grep -v grep").stdout.strip().splitlines()
    return len(out)

def load_services():
    try:
        with open(SERVICES_FILE,'r') as f: return json.load(f)
    except Exception:
        return {"services":[]}

def reality():
    ports=list_listening()
    cpu, mem = cpu_mem()
    pyc=python_procs()
    svcs=load_services().get("services",[])
    checks=[]
    for s in svcs:
        name=s.get('name'); port=int(s.get('port',0)); pidfile=os.path.expanduser(s.get('pidfile',''))
        listening = port in ports
        pid=None
        if pidfile and os.path.exists(pidfile):
            try:
                with open(pidfile) as pf: pid=int(pf.read().strip())
            except Exception: pid=None
        checks.append({"name":name,"port":port,"listening":listening,"pid":pid})
    return {"timestamp":int(time.time()),"cpu_pct":cpu,"mem_pct":mem,"python_processes":pyc,"listening_ports":ports,"services":checks}

if __name__=="__main__":
    data=reality()
    os.makedirs(os.path.dirname(STATUS_FILE), exist_ok=True)
    with open(STATUS_FILE,'w') as f: json.dump(data,f,indent=2)
    print(json.dumps(data))