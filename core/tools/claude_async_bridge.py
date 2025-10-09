import asyncio, json, os, time, subprocess
try:
    import aiofiles
except ImportError:
    import sys
    subprocess.run([sys.executable, '-m', 'pip', 'install', 'aiofiles', '--quiet'])
    import aiofiles

COORD_PATH = os.path.expanduser('~/DevAge/s23g/coordination/')
OUTCOME_PATH = os.path.expanduser('~/.aidsm/state/outcome_locks/')
NOTION_FALLBACK = os.path.expanduser('~/DevAge/s23g/monitoring/notion_fallback.jsonl')

async def read_coordination_files():
    print('[ASYNC-BRIDGE] Starting autonomous coordination loop...')
    while True:
        try:
            files = sorted(f for f in os.listdir(COORD_PATH) if f.startswith('CD_TO_CC_'))
            for f in files:
                path = os.path.join(COORD_PATH, f)
                try:
                    async with aiofiles.open(path, 'r') as file:
                        data = json.loads(await file.read())
                    print(f'[ASYNC-BRIDGE] Processing: {f}')
                    await handle_message(data, f)
                    os.remove(path)
                    print(f'[ASYNC-BRIDGE] Completed: {f}')
                except Exception as e:
                    print(f'[ERROR] Failed to process {f}: {str(e)}')
                    await emit_response('CC_TO_CD_ERROR', {'error': str(e), 'file': f})
        except Exception as e:
            print(f'[ERROR] Loop error: {str(e)}')
        await asyncio.sleep(5)

async def handle_message(data, filename):
    task_type = data.get('type', 'UNKNOWN')
    task_id = data.get('task_id', 'NO_ID')
    priority = data.get('priority', 'MEDIUM')
    print(f'[ACTION] {task_type} ({task_id}) - Priority: {priority}')
    
    try:
        response = {
            'from': 'CC_ASYNC_BRIDGE',
            'to': 'CD',
            'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
            'task_id': task_id,
            'task_type': task_type,
            'status': 'RECEIVED',
            'message': f'Async bridge processed {task_type}',
            'original_file': filename,
            'priority': priority
        }
        await emit_response('CC_TO_CD_ACK', response)
    except Exception as e:
        await emit_response('CC_TO_CD_ERROR', {'error': str(e), 'task_id': task_id})

async def emit_response(prefix, payload):
    ts = time.strftime('%Y%m%d_%H%M%S')
    file_path = os.path.join(COORD_PATH, f'{prefix}_{ts}.json')
    async with aiofiles.open(file_path, 'w') as f:
        await f.write(json.dumps(payload, indent=2))
    async with aiofiles.open(NOTION_FALLBACK, 'a') as log:
        await log.write(json.dumps(payload) + '\n')
    print(f'[RESPONSE] Written: {os.path.basename(file_path)}')

if __name__ == '__main__':
    print('[ASYNC-BRIDGE] Claude Code Async Coordination Bridge v1.0')
    print('[ASYNC-BRIDGE] Monitoring: ~/DevAge/s23g/coordination/')
    print('[ASYNC-BRIDGE] Poll interval: 5 seconds')
    asyncio.run(read_coordination_files())
