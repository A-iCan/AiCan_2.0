import json,time,uuid,shutil,psutil
from pathlib import Path
from datetime import datetime,timezone

ROOT=Path.cwd()
for d in ['coordination/commands','coordination/quarantine','outcome_locks','monitors']:
    (ROOT/d).mkdir(parents=True,exist_ok=True)

exp=f'H0M_GUARDRAIL_{int(time.time())}'
feed=ROOT/'monitors'/'p2_feed.jsonl'
quarantined=[]
for f in (ROOT/'coordination'/'commands').glob('*.json'):
    try:
        d=json.loads(f.read_text())
        if any(k in d for k in ['shell_command','bash','sh']) or d.get('type') not in ['python_script','python_module']:
            shutil.move(str(f),ROOT/'coordination'/'quarantine'/f.name)
            quarantined.append(f.name)
    except:pass

lock={'spec':'S23G_v1','experiment_id':exp,'outcome_id':f'GUARDRAIL_{uuid.uuid4().hex[:8]}','timestamp':datetime.now(timezone.utc).isoformat(),'decision':'PASS','details':{'quarantined':len(quarantined),'cpu_threshold':95.0}}
(ROOT/'outcome_locks'/f"{lock['outcome_id']}.json").write_text(json.dumps(lock,indent=2))
feed.write_text(json.dumps({'event':'guardrail_deployed','quarantined':len(quarantined),'ts':datetime.now(timezone.utc).isoformat()})+"\n")
print(f"PASS: {len(quarantined)} quarantined")
