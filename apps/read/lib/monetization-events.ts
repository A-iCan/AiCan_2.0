/**
 * Monetization event wiring for H1/H2/H3
 * - Emit experiment assignment and KPI events to analytics + local bus
 *
 * Usage:
 *   import { trackExperimentAssignment, trackEvent } from './monetization-events';
 *   await trackExperimentAssignment({ experimentId: 'H1_pricing_compare', userId, variant });
 *   await trackEvent('pricing_cta_click', { experiment: 'H1_pricing_compare', variant, product: 'premium' });
 */

type Payload = Record<string, any>;

const ANALYTICS_WRITE_KEY = process.env.ANALYTICS_WRITE_KEY || '';
const BUS_FILE = process.env.LOCAL_BUS_OUTBOX || '/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl';

/**
 * Lightweight emitter:
 * 1) Logs to analytics provider (placeholder)
 * 2) Appends JSONL message to local bus outbox (best-effort)
 */
export async function emitEvent(name: string, payload: Payload = {}) {
  // 1) Analytics provider stub (replace with provider call)
  try {
    if (ANALYTICS_WRITE_KEY) {
      // TODO: replace with real SDK call:
      // analytics.track({ event: name, properties: payload });
      console.debug('[analytics] track', { event: name, properties: payload });
    } else {
      console.debug('[analytics] not configured -', name, payload);
    }
  } catch (err) {
    console.warn('[analytics] emit failed', err);
  }

  // 2) Local bus append for coordination / offline ingestion (server-side only)
  try {
    if (typeof window === 'undefined') {
      // Lazy require to avoid bundling in browser builds
      // eslint-disable-next-line @typescript-eslint/no-var-requires
      const fs = require('fs');
      const msg = {
        from: 'CG',
        to: ['ALL'],
        type: 'EVENT',
        ts: new Date().toISOString(),
        payload: { name, ...payload },
      };
      try {
        fs.appendFileSync(BUS_FILE, JSON.stringify(msg) + '\n', { encoding: 'utf8' });
      } catch (err) {
        // best-effort; do not throw
        console.debug('[bus] append failed', (err as any)?.message || err);
      }
    }
  } catch (err) {
    console.debug('[emitEvent] bus append error', err);
  }
}

/**
 * Track experiment assignment
 */
export async function trackExperimentAssignment({
  experimentId,
  variant,
  userId,
  extra = {},
}: {
  experimentId: string;
  variant: string;
  userId?: string | number;
  extra?: Payload;
}) {
  await emitEvent('experiment_assignment', { experimentId, variant, userId, extra });
}

/**
 * Track custom monetization events (CTA clicks, checkout start, purchase_complete, cancel_flow_open, pause_requested)
 */
export async function trackEvent(eventName: string, data: Payload = {}) {
  await emitEvent(eventName, data);
}

