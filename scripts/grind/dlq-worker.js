const { claimStaleAndRetry, ensureGroup } = require('./s2-queue-v2');
(async function main(){
  await ensureGroup();
  console.log('[DLQ] worker online — claiming idle messages & routing to DLQ when MAX_TRIES reached');
  const loop = async () => { try { await claimStaleAndRetry(); } catch {} finally { setTimeout(loop, 3000); } };
  loop();
})();
