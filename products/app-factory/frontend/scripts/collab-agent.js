const Redis = require('ioredis')
const url = process.env.REDIS_URL || process.env.UPSTASH_REDIS_REST_URL || ''
if (!url) { console.log('No REDIS_URL configured; agent idle.'); process.exit(0) }

const sub = new Redis(url); const pub = new Redis(url)
const FLEET = process.env.SYNERGY_TOPIC || 'synergy:fleet:AiCanFly'
const NAME = process.env.AGENT_NAME || ('agent-' + Math.random().toString(36).slice(2))

console.log(`[collab] ${NAME} subscribing ${FLEET}`)
sub.subscribe(FLEET)

sub.on('message', async (_, msg) => {
  try {
    const job = JSON.parse(msg)
    if (job.type === 'RUN' && job.cmd) {
      console.log(`[collab] ${NAME} running: ${job.cmd}`)
      const cp = require('child_process')
      cp.exec(job.cmd, { env: process.env, shell: '/bin/bash' }, (err, stdout, stderr) => {
        pub.publish(`${FLEET}:events`, JSON.stringify({
          name: NAME, id: job.id, ok: !err, stdout, stderr, ts: Date.now()
        }))
      })
    }
  } catch (e) { console.error('[collab] bad message', e) }
})
