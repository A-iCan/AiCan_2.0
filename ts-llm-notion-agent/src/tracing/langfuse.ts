import { Langfuse } from "langfuse";

export interface TraceMeta {
  model?: string;
  source?: string;
  goal?: string;
  repo?: string | null;
}

export class Tracer {
  private lf: Langfuse | null = null;
  private _traceId: string | null = null;
  private _started = false;

  constructor() {
    const host = process.env.LANGFUSE_HOST;
    const pk = process.env.LANGFUSE_PUBLIC_KEY;
    const sk = process.env.LANGFUSE_SECRET_KEY;
    if (host && pk && sk) {
      this.lf = new Langfuse({ publicKey: pk, secretKey: sk, baseUrl: host });
    }
  }

  get traceId() {
    return this._traceId;
  }

  get started() {
    return this._started;
  }

  async start(name: string, meta: TraceMeta) {
    if (!this.lf || this._started) return;
    const trace = await this.lf.trace({ name, input: meta });
    this._traceId = trace.id;
    this._started = true;
  }

  async event(name: string, data: any) {
    if (!this.lf || !this._traceId) return;
    await this.lf.event({ traceId: this._traceId, name, input: data });
  }

  async span(name: string, data?: any) {
    if (!this.lf || !this._traceId) return;
    const span = await this.lf.span({ traceId: this._traceId, name, input: data });
    return span;
  }

  async end() {
    if (!this.lf) return;
    try {
      await this.lf.flush();
    } catch {}
    this._started = false;
  }

  static traceUrl(traceId: string | null) {
    const prefix = process.env.LANGFUSE_TRACE_URL_PREFIX;
    if (!traceId || !prefix) return null;
    return `${prefix}/${traceId}`;
  }
}
