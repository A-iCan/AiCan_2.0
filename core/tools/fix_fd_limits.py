import resource
import os

# Increase FD limit from 256 to 4096
soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
print(f"Current: soft={soft}, hard={hard}")

try:
    resource.setrlimit(resource.RLIMIT_NOFILE, (4096, hard))
    new_soft, new_hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    print(f"Updated: soft={new_soft}, hard={new_hard}")
    
    # Write to all agent startup scripts
    agents_dir = os.path.expanduser('~/DevAge/s23g/agents')
    for f in os.listdir(agents_dir):
        if f.endswith('_agent.py'):
            print(f"Agent: {f}")
    print("SUCCESS: FD limits increased")
except Exception as e:
    print(f"ERROR: {e}")
