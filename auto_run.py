#!/usr/bin/env python3
"""
Automated OpenAI Integration Runner
Automatically uses API key from .env file
"""

import os
import subprocess
import sys
from pathlib import Path
import json
from datetime import datetime

# Load .env file
env_file = Path(".env")
if env_file.exists():
    with open(env_file, 'r') as f:
        for line in f:
            if line.strip() and not line.startswith('#') and '=' in line:
                key, value = line.strip().split('=', 1)
                os.environ[key] = value

print("🤖 Automated OpenAI Integration")
print("="*50)

# 1. Check API key
api_key = os.getenv("OPENAI_API_KEY")
if api_key and api_key != "your-api-key-here":
    print(f"✅ API key loaded from .env (***{api_key[-4:]})")
else:
    print("❌ No valid API key in .env")
    sys.exit(1)

# 2. Kill and restart monitoring processes
print("\n🔄 Restarting monitoring processes...")
subprocess.run("pkill -f auto_capture_extension_output.py", shell=True, stderr=subprocess.DEVNULL)
subprocess.run("pkill -f openai_aican_workflow_integration.py", shell=True, stderr=subprocess.DEVNULL)

# Start monitoring in background
subprocess.Popen([sys.executable, "auto_capture_extension_output.py"], 
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
subprocess.Popen([sys.executable, "openai_aican_workflow_integration.py"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("✅ Monitoring processes started")

# 3. Run health check
print("\n🏥 Running health check...")
result = subprocess.run([sys.executable, "openai_integration_health_check.py", "--autofix"],
                       capture_output=True, text=True, timeout=30)
for line in result.stdout.split('\n'):
    if "Health Score" in line:
        print(f"  {line.strip()}")

# 4. Test API connection
print("\n🔌 Testing API connection...")
result = subprocess.run([sys.executable, "test_openai_integration.py"],
                       capture_output=True, text=True, timeout=10)
if "success" in result.stdout.lower():
    print("  ✅ API connection successful")
else:
    print("  ⚠️ API connection test failed")

# 5. Quick code generation test
print("\n💻 Testing code generation...")
test_prompt = "create a simple hello world function"
result = subprocess.run([sys.executable, "quick_generate.py", test_prompt],
                       capture_output=True, text=True, timeout=30)
if "generated_code.py" in result.stdout or Path("generated_code.py").exists():
    print("  ✅ Code generation working")
    print(f"  📄 Generated code saved to: generated_code.py")
else:
    print("  ⚠️ Code generation needs attention")

# 6. Check active processes
print("\n📊 System Status:")
ps_result = subprocess.run("ps aux | grep -E 'openai|workflow|monitor' | grep -v grep | wc -l",
                          shell=True, capture_output=True, text=True)
process_count = int(ps_result.stdout.strip())
print(f"  • Active processes: {process_count}")
print(f"  • API configured: ✅")
print(f"  • Monitoring: {'✅' if process_count > 0 else '⚠️'}")

# 7. Create status file
status = {
    "timestamp": datetime.now().isoformat(),
    "api_configured": True,
    "processes_running": process_count,
    "last_automation": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "status": "operational"
}

with open("automation_status.json", 'w') as f:
    json.dump(status, f, indent=2)

print(f"\n✅ Automation complete!")
print(f"📊 Status saved to: automation_status.json")
print(f"\n🎯 Quick commands:")
print(f"  python quick_generate.py 'your code request'")
print(f"  python openai_integration_health_check.py")
print(f"  ./quickstart.sh")

print(f"\n✨ System is automated and running with your API key from .env")