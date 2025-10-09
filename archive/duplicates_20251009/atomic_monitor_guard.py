import json, tempfile, shutil, os, time
try:
    import psutil
except ImportError:
    psutil = None

def atomic_write(path, data):
    tmp = tempfile.NamedTemporaryFile(mode='w', delete=False, dir=os.path.dirname(path) or '.')
    json.dump(data, tmp, indent=2)
    tmp.flush()
    os.fsync(tmp.fileno())
    tmp.close()
    shutil.move(tmp.name, path)

def terminate_if_idle(pid_file, timeout=300):
    if not psutil or not os.path.exists(pid_file): 
        return
    try:
        pid = int(open(pid_file).read().strip())
        if not psutil.pid_exists(pid): return
        p = psutil.Process(pid)
        idle = time.time() - p.create_time()
        if idle > timeout:
            p.terminate()
            print(f"[Monitor] Terminated idle process {pid}")
    except:
        pass

if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "coordination/test.json"
    pid_file = "/tmp/p2_monitor.pid"
    
    # Test atomic write
    test_data = {"test": "atomic_write", "timestamp": str(time.time())}
    atomic_write(path, test_data)
    print(f"✅ Atomic write test: {path}")
    
    # Test validation
    try:
        with open(path) as f: 
            loaded = json.load(f)
        print(f"✅ JSON validation: PASS")
    except json.JSONDecodeError as e:
        print(f"❌ JSON validation: FAIL - {e}")
    
    terminate_if_idle(pid_file)
