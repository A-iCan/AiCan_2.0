/**
 * Redis Streams helpers for S² FlyOps grind loop.
 * Provides durable task queue with consumer groups for at-least-once delivery.
 *
 * Streams: s2:grind (tasks)
 * Group:   flyops
 *
 * Industry best practices:
 * - Consumer groups for parallel processing
 * - ACK mechanism for reliability
 * - Pending message recovery
 * - Dead letter queue for failed tasks
 */
const { createClient } = require('redis');

const url = process.env.S2_REDIS_URL || 'redis://127.0.0.1:6379';
const STREAM = 's2:grind';
const GROUP = 'flyops';
const DLQ_STREAM = 's2:grind.dlq';

async function client() {
  const c = createClient({ url });
  await c.connect();
  return c;
}

async function ensureGroup() {
  const c = await client();
  try {
    // Create main processing group
    await c.xGroupCreate(STREAM, GROUP, '0', { MKSTREAM: true });
    console.log(`✅ Created Redis Streams group: ${GROUP}`);
  } catch (e) {
    if (!String(e.message || '').includes('BUSYGROUP')) {
      console.error('❌ xGroupCreate error:', e.message);
    }
    // Group already exists - this is normal
  }

  try {
    // Create dead letter queue group
    await c.xGroupCreate(DLQ_STREAM, `${GROUP}-dlq`, '0', { MKSTREAM: true });
  } catch (e) {
    if (!String(e.message || '').includes('BUSYGROUP')) {
      console.error('❌ DLQ xGroupCreate error:', e.message);
    }
  }

  await c.quit();
}

async function enqueue(type, payload = {}) {
  const c = await client();
  const taskData = {
    type,
    payload: JSON.stringify(payload),
    enqueued_at: Date.now(),
    retries: 0,
    priority: payload.priority || 'normal'
  };

  const id = await c.xAdd(STREAM, '*', taskData);
  console.log(`📥 Enqueued task: ${type} (${id})`);
  await c.quit();
  return id;
}

async function ack(c, id) {
  try {
    await c.xAck(STREAM, GROUP, id);
    console.log(`✅ Acknowledged task: ${id}`);
  } catch (e) {
    console.error('❌ ACK error:', e.message);
  }
}

async function moveToDLQ(c, id, error, taskData) {
  try {
    const dlqData = {
      ...taskData,
      original_id: id,
      failed_at: Date.now(),
      error: String(error),
      retries: Number(taskData.retries || 0) + 1
    };

    await c.xAdd(DLQ_STREAM, '*', dlqData);
    await c.xAck(STREAM, GROUP, id); // ACK to remove from pending
    console.log(`☠️  Moved to DLQ: ${id} - ${error}`);
  } catch (e) {
    console.error('❌ DLQ move error:', e.message);
  }
}

async function getStats() {
  const c = await client();
  try {
    const streamInfo = await c.xInfoStream(STREAM).catch(() => ({ length: 0 }));
    const dlqInfo = await c.xInfoStream(DLQ_STREAM).catch(() => ({ length: 0 }));
    const groupInfo = await c.xInfoGroups(STREAM).catch(() => []);

    const stats = {
      stream_length: streamInfo.length || 0,
      dlq_length: dlqInfo.length || 0,
      consumer_groups: groupInfo.length || 0,
      pending_messages: 0
    };

    // Get pending message count for our group
    if (groupInfo.length > 0) {
      const ourGroup = groupInfo.find(g => g.name === GROUP);
      stats.pending_messages = ourGroup ? ourGroup.pending : 0;
    }

    return stats;
  } catch (e) {
    console.error('❌ Stats error:', e.message);
    return { error: e.message };
  } finally {
    await c.quit();
  }
}

module.exports = {
  STREAM,
  GROUP,
  DLQ_STREAM,
  ensureGroup,
  enqueue,
  ack,
  moveToDLQ,
  getStats,
  client
};
