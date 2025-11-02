export type BreakerState = 'closed'|'open'|'half-open';

export class CircuitBreaker {
  private failures = 0;
  private lastOpenedAt = 0;
  constructor(
    private opts = { failureThreshold: 5, cooldownMs: 10_000, halfOpenMax: 1 }
  ){}
  state(now = Date.now()): BreakerState {
    if (this.failures < this.opts.failureThreshold) return 'closed';
    const since = now - this.lastOpenedAt;
    return since >= this.opts.cooldownMs ? 'half-open' : 'open';
  }
  async exec<T>(fn:()=>Promise<T>): Promise<T> {
    const s = this.state();
    if (s === 'open') throw new Error('breaker_open');
    try {
      const res = await fn();
      // success → reset if half-open
      if (this.failures >= this.opts.failureThreshold) this.failures = 0;
      return res;
    } catch (e) {
      this.failures++;
      if (this.failures === this.opts.failureThreshold) this.lastOpenedAt = Date.now();
      throw e;
    }
  }
}