/**
 * Cloud Run handler for BSX Coach API
 *
 * Handles /api/v1/simulate requests with EV-based arrangement ranking and
 * processes Google Cloud Pub/Sub directives for P0 orchestration.
 *
 * SOP v25.1 compliant
 * Framework: NNP, F2S2, H0M
 */

import express, { Request, Response } from 'express';
import { rankByEV, RankByEVOptions } from './bsx-engine';
import { SecretManagerServiceClient } from '@google-cloud/secret-manager';
import { PubSub, Message } from '@google-cloud/pubsub';

type DirectiveMessage = {
  action: string;
  payload?: Record<string, unknown>;
  correlationId?: string;
  priority?: string;
  metadata?: Record<string, unknown>;
};

type TestResult = {
  name: string;
  success: boolean;
  status?: number;
  message?: string;
  details?: Record<string, unknown>;
};

type TestSuiteOutcome = {
  ok: boolean;
  results: TestResult[];
};

const app = express();

// Middleware
app.use(express.json());

const pubSubClient = new PubSub();
const secretManagerClient = new SecretManagerServiceClient();

const PROJECT_ID = process.env.GCP_PROJECT_ID ?? 'gen-lang-client-0749691400';
const DIRECTIVES_TOPIC = process.env.DIRECTIVES_TOPIC_NAME ?? 'gg-p0-directives';
const STATUS_TOPIC = process.env.STATUS_TOPIC_NAME ?? 'gg-p0-status';
const DIRECTIVES_SUBSCRIPTION = process.env.DIRECTIVES_SUBSCRIPTION ?? process.env.DIRECTIVES_SUBSCRIPTION_NAME;
const DIRECTIVE_SUBSCRIPTION = process.env.DIRECTIVE_SUBSCRIPTION_NAME ?? '';
const JULES_SECRET_NAME = process.env.JULES_SECRET_NAME ?? `projects/${PROJECT_ID}/secrets/JULES_API_KEY/versions/latest`;
const SECRET_CACHE_TTL_MS = 15 * 60 * 1000; // 15 minutes
const SAMPLE_HAND = ['AS', 'KH', 'QD', 'JC', 'TC', '9H', '8D', '7C', '6S', '5H', '4D', '3C', '2S'];

// Pub/Sub topics
const directivesTopic = pubSubClient.topic(DIRECTIVES_TOPIC);
const statusTopic = pubSubClient.topic(STATUS_TOPIC);

let cachedSecret: { value: string; expiresAt: number } | null = null;

async function getJulesApiKey(): Promise<string> {
  const now = Date.now();
  if (cachedSecret && cachedSecret.expiresAt > now) {
    return cachedSecret.value;
  }

  const [version] = await secretManagerClient.accessSecretVersion({
    name: JULES_SECRET_NAME
  });

  const secretValue = version.payload?.data?.toString();
  if (!secretValue) {
    throw new Error('Secret Manager returned empty payload for JULES_API_KEY');
  }

  cachedSecret = {
    value: secretValue,
    expiresAt: now + SECRET_CACHE_TTL_MS
  };

  return secretValue;
}

async function publishStatus(message: Record<string, unknown>): Promise<boolean> {
  const payload = {
    schema: 'v3',
    sop_version: 'v25.1',
    priority: message.priority ?? 'P1',
    type: message.type ?? 'STATUS',
    correlation_id: message.correlation_id ?? `cu1-status-${Date.now()}`,
    idempotency_key: message.idempotency_key ?? `idem-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
    timestamp: new Date().toISOString(),
    agent_id: 'Cursor-User-1',
    agent_name: 'Cursor User 1 (Cloud Run)',
    to: message.to ?? ['Google-Gemini'],
    verification: {
      mvg_timestamp: new Date().toISOString(),
      freshness_seconds: 0
    },
    sop_compliance: {
      sop_version: 'v25.1',
      framework_compliance: ['NNP', 'F2S2', 'H0M']
    },
    payload: message.payload ?? message
  };

  try {
    await statusTopic.publishMessage({ json: payload });
    console.log(`[Pub/Sub] Published STATUS to ${STATUS_TOPIC}:`, payload.correlation_id);
    return true;
  } catch (error) {
    console.error('[Pub/Sub] Failed to publish status message', error);
    return false;
  }
}

async function startDirectiveListener(): Promise<void> {
  if (!DIRECTIVE_SUBSCRIPTION) {
    console.warn('[pubsub] DIRECTIVE_SUBSCRIPTION_NAME not configured; pull listener disabled');
    return;
  }

  const subscription = pubSubClient.subscription(DIRECTIVE_SUBSCRIPTION, {
    flowControl: {
      maxMessages: Number(process.env.DIRECTIVE_SUBSCRIBER_MAX_MESSAGES ?? 10)
    }
  });

  subscription.on('message', async (message) => {
    let directive: DirectiveMessage | null = null;

    try {
      directive = JSON.parse(message.data.toString()) as DirectiveMessage;
      if (!directive?.action || typeof directive.action !== 'string') {
        throw new Error('Directive payload missing action string');
      }
    } catch (error) {
      console.error('[pubsub] Failed to decode directive', error);
      await publishStatus({
        status: 'FAILED',
        action: 'decode_directive',
        error: error instanceof Error ? error.message : String(error)
      });
      message.ack();
      return;
    }

    try {
      await handleDirective(directive);
      message.ack();
    } catch (error) {
      console.error('[pubsub] Directive handler error', error);
      await publishStatus({
        correlation_id: directive?.correlationId ?? null,
        status: 'FAILED',
        action: directive?.action,
        error: error instanceof Error ? error.message : String(error)
      });
      message.ack();
    }
  });

  subscription.on('error', async (error) => {
    console.error('[pubsub] Subscription error', error);
    await publishStatus({
      status: 'FAILED',
      action: 'subscription_error',
      error: error?.message ?? String(error)
    });
  });

  console.log(`[pubsub] listening on subscription ${DIRECTIVE_SUBSCRIPTION}`);
}

// Pub/Sub subscriber for directives
async function setupDirectivesSubscriber(): Promise<void> {
  const subscriptionName = `${DIRECTIVES_TOPIC}-sub`;
  
  try {
    // Get or create subscription
    let subscription = pubSubClient.subscription(subscriptionName);
    const [exists] = await subscription.exists();
    
    if (!exists) {
      console.log(`[Pub/Sub] Creating subscription: ${subscriptionName}`);
      [subscription] = await directivesTopic.createSubscription(subscriptionName, {
        pushConfig: {
          pushEndpoint: `${process.env.SERVICE_URL || 'https://copy-of-copy-of-bsx-hand-arranger-448945015343.us-west1.run.app'}/internal/pubsub/directives`
        }
      });
    }

    // For pull-based (development/testing)
    subscription.on('message', async (message: Message) => {
      try {
        const data = JSON.parse(message.data.toString());
        console.log(`[Pub/Sub] Received directive:`, data.action);
        
        await handleDirective(data);
        message.ack();
      } catch (error) {
        console.error('[Pub/Sub] Error processing directive:', error);
        message.nack();
      }
    });

    console.log(`[Pub/Sub] Subscriber listening on ${DIRECTIVES_TOPIC}`);
  } catch (error) {
    console.error('[Pub/Sub] Failed to setup subscriber:', error);
  }
}

async function createJulesSession(sessionRequest: unknown): Promise<Record<string, unknown>> {
  const apiKey = await getJulesApiKey();
  const response = await fetch('https://jules.googleapis.com/v1alpha/sessions', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Goog-Api-Key': apiKey
    },
    body: JSON.stringify(sessionRequest)
  });

  let body: Record<string, unknown> = {};
  try {
    body = await response.json();
  } catch (error) {
    console.warn('Jules API returned non-JSON response', error);
  }

  if (!response.ok) {
    throw new Error(`Jules API error (${response.status}): ${JSON.stringify(body)}`);
  }

  return body;
}

async function checkMonetization401(config: Record<string, unknown>): Promise<TestResult> {
  const baseUrl = (config.monetizedApiBaseUrl as string) ?? process.env.MONETIZED_API_BASE_URL;
  if (!baseUrl) {
    return {
      name: 'monetization_401',
      success: false,
      message: 'MONETIZED_API_BASE_URL not configured'
    };
  }

  try {
    const response = await fetch(`${baseUrl.replace(/\/$/, '')}/api/bsx/advise`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ cards: SAMPLE_HAND, mode: 'ultra' })
    });

    return {
      name: 'monetization_401',
      success: response.status === 401,
      status: response.status,
      message: response.status === 401 ? 'Received expected 401 response' : 'Unexpected response status'
    };
  } catch (error) {
    return {
      name: 'monetization_401',
      success: false,
      message: `Request failed: ${error instanceof Error ? error.message : String(error)}`
    };
  }
}

async function checkMonetization200(config: Record<string, unknown>): Promise<TestResult> {
  const baseUrl = (config.monetizedApiBaseUrl as string) ?? process.env.MONETIZED_API_BASE_URL;
  const apiKey = (config.monetizedApiKey as string) ?? process.env.MONETIZED_API_KEY;

  if (!baseUrl) {
    return {
      name: 'monetization_200',
      success: false,
      message: 'MONETIZED_API_BASE_URL not configured'
    };
  }

  if (!apiKey) {
    return {
      name: 'monetization_200',
      success: false,
      message: 'MONETIZED_API_KEY not configured'
    };
  }

  try {
    const response = await fetch(`${baseUrl.replace(/\/$/, '')}/api/bsx/advise`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'x-api-key': apiKey
      },
      body: JSON.stringify({ cards: SAMPLE_HAND, mode: 'ultra' })
    });

    return {
      name: 'monetization_200',
      success: response.status === 200,
      status: response.status,
      message: response.status === 200 ? 'Received expected 200 response' : 'Unexpected response status'
    };
  } catch (error) {
    return {
      name: 'monetization_200',
      success: false,
      message: `Request failed: ${error instanceof Error ? error.message : String(error)}`
    };
  }
}

async function busPingPong(): Promise<TestResult> {
  const correlationId = `cu1-bus-ping-${Date.now()}`;
  const published = await publishStatus({
    type: 'PING',
    correlation_id: correlationId,
    status: 'COMPLETE',
    action: 'bus_ping',
    message: 'Bus ping acknowledgement',
    test: true
  });

  return {
    name: 'bus_ping',
    success: published,
    message: published ? 'Status message published to Pub/Sub bus' : 'Failed to publish status message',
    details: { correlationId }
  };
}

async function runTestSuite(config: Record<string, unknown>): Promise<TestSuiteOutcome> {
  const results: TestResult[] = [];

  const monetization401 = await checkMonetization401(config);
  results.push(monetization401);

  const monetization200 = await checkMonetization200(config);
  results.push(monetization200);

  const busTest = await busPingPong();
  results.push(busTest);

  const ok = results.every((result) => result.success);
  return { ok, results };
}

async function handleDirective(directive: DirectiveMessage): Promise<void> {
  const correlationId = directive.correlationId ?? directive.correlation_id ?? `cu1-directive-${Date.now()}`;
  const action = directive.action?.toLowerCase() ?? 'unknown';

  switch (action) {
    case 'ping':
    case 'PING': {
      await publishStatus({
        correlation_id: correlationId,
        priority: 'P1',
        type: 'STATUS',
        payload: {
          action: 'ping_response',
          status: 'COMPLETE',
          message: 'PONG_COMPLETE',
          timestamp: new Date().toISOString()
        }
      });
      return;
    }
    case 'run_jules_session': {
      const sessionPayload = directive.payload?.session ?? directive.payload?.sessionPayload ?? directive.payload;
      if (!sessionPayload || typeof sessionPayload !== 'object') {
        throw new Error('Directive missing session payload');
      }

      const julesResponse = await createJulesSession(sessionPayload);
      await publishStatus({
        correlation_id: correlationId,
        status: 'COMPLETE',
        action: 'run_jules_session',
        details: {
          sessionId: julesResponse.id ?? julesResponse.name,
          url: julesResponse.url
        }
      });
      return;
    }
    case 'run_test_suite': {
      const outcome = await runTestSuite(directive.payload ?? {});
      await publishStatus({
        correlation_id: correlationId,
        status: outcome.ok ? 'COMPLETE' : 'FAILED',
        action: 'run_test_suite',
        details: outcome
      });
      if (!outcome.ok) {
        throw new Error('One or more test cases failed');
      }
      return;
    }
    default: {
      await publishStatus({
        correlation_id: correlationId,
        status: 'FAILED',
        action: directive.action,
        error: 'UNKNOWN_ACTION'
      });
      throw new Error(`Unknown directive action: ${directive.action}`);
    }
  }
}

function parseDirectiveString(raw: string): DirectiveMessage {
  let directive: DirectiveMessage;
  try {
    directive = JSON.parse(raw);
  } catch (error) {
    throw new Error(`Failed to parse directive payload: ${error instanceof Error ? error.message : String(error)}`);
  }

  if (!directive?.action || typeof directive.action !== 'string') {
    throw new Error('Directive payload missing action string');
  }

  return directive;
}

function parseDirectiveBuffer(buffer: Buffer): DirectiveMessage {
  return parseDirectiveString(buffer.toString('utf8'));
}

function decodeDirectiveRequest(body: any): DirectiveMessage {
  if (!body?.message?.data) {
    throw new Error('Missing message data in Pub/Sub push request');
  }

  const buffer = Buffer.from(body.message.data, 'base64');
  return parseDirectiveBuffer(buffer);
}

// Health check endpoint
app.get('/health', (_req: Request, res: Response) => {
  res.json({
    status: 'ok',
    engine_version: 'bsx-0.2.0',
    timestamp: new Date().toISOString()
  });
});

// Pub/Sub directive endpoint
app.post('/internal/pubsub/directives', async (req: Request, res: Response) => {
  let directive: DirectiveMessage | null = null;

  try {
    directive = decodeDirectiveRequest(req.body);
  } catch (error) {
    await publishStatus({
      status: 'FAILED',
      action: 'decode_directive',
      error: error instanceof Error ? error.message : String(error)
    });
    return res.status(400).json({
      error: 'Invalid directive payload',
      message: error instanceof Error ? error.message : String(error)
    });
  }

  try {
    await handleDirective(directive);
    return res.status(204).send();
  } catch (error) {
    await publishStatus({
      correlation_id: directive.correlationId ?? null,
      status: 'FAILED',
      action: directive.action,
      error: error instanceof Error ? error.message : String(error)
    });
    return res.status(204).send();
  }
});

// Main simulation endpoint
app.post('/api/v1/simulate', async (req: Request, res: Response) => {
  const t0 = Date.now();

  try {
    const {
      cards,
      sims = 8000,
      opponents = 1,
      rules_version = 'v1',
      opponentArchetype = 'GTO'
    } = req.body || {};

    // Validate input
    if (!Array.isArray(cards) || cards.length !== 13) {
      return res.status(400).json({
        error: 'Invalid hand',
        message: 'Must provide exactly 13 cards as an array'
      });
    }

    if (typeof sims !== 'number' || sims < 1000 || sims > 50000) {
      return res.status(400).json({
        error: 'Invalid sims parameter',
        message: 'sims must be between 1000 and 50000'
      });
    }

    if (!['GTO', 'Conservative', 'RoyaltyChaser'].includes(opponentArchetype)) {
      return res.status(400).json({
        error: 'Invalid opponentArchetype',
        message: 'Must be one of: GTO, Conservative, RoyaltyChaser'
      });
    }

    // Rank arrangements by EV
    const options: RankByEVOptions = {
      k: 5,
      sims,
      rulesVersion: rules_version,
      opponentArchetype: opponentArchetype as 'GTO' | 'Conservative' | 'RoyaltyChaser',
      opponents
    };

    const topK = rankByEV(cards, options);

    if (topK.length === 0) {
      return res.status(400).json({
        error: 'No valid arrangements found',
        message: 'All candidate arrangements resulted in fouls'
      });
    }

    const best = topK[0];
    const t1 = Date.now();

    // Response
    res.json({
      topK,
      stats: best?.ev ?? null,
      meta: {
        engine_version: 'bsx-0.2.0',
        rules_version,
        latency_ms: t1 - t0,
        sims_actual: sims,
        opponents_actual: opponents,
        opponent_archetype: opponentArchetype
      }
    });
  } catch (error: any) {
    const t1 = Date.now();
    console.error('Simulation error:', error);

    res.status(500).json({
      error: 'Internal server error',
      message: error?.message ?? String(error),
      meta: {
        engine_version: 'bsx-0.2.0',
        latency_ms: t1 - t0
      }
    });
  }
});

// Error handling middleware
app.use((err: Error, _req: Request, res: Response, _next: express.NextFunction) => {
  console.error('Unhandled error:', err);
  res.status(500).json({
    error: 'Internal server error',
    message: err.message
  });
});

function startDirectiveSubscriber(): void {
  if (!DIRECTIVES_SUBSCRIPTION) {
    console.warn('[bsx-coach] DIRECTIVES_SUBSCRIPTION not configured; pull subscriber disabled');
    return;
  }

  const subscription = pubSubClient.subscription(DIRECTIVES_SUBSCRIPTION, {
    flowControl: {
      maxMessages: 1
    }
  });

  subscription.on('message', async (message) => {
    let directive: DirectiveMessage | null = null;

    try {
      directive = parseDirectiveBuffer(message.data as Buffer);
    } catch (error) {
      await publishStatus({
        status: 'FAILED',
        action: 'decode_directive',
        error: error instanceof Error ? error.message : String(error)
      });
      message.ack();
      return;
    }

    try {
      await handleDirective(directive);
      message.ack();
    } catch (error) {
      await publishStatus({
        correlation_id: directive?.correlationId ?? null,
        status: 'FAILED',
        action: directive?.action,
        error: error instanceof Error ? error.message : String(error)
      });
      message.nack();
    }
  });

  subscription.on('error', (error) => {
    console.error('[bsx-coach] directive subscriber error', error);
  });

  console.log('[bsx-coach] directive subscriber started', { subscription: DIRECTIVES_SUBSCRIPTION });
}

// Initialize Pub/Sub subscriber on startup
if (require.main === module) {
  const port = Number(process.env.PORT ?? 8080);
  
  // Setup Pub/Sub subscriber (only if not using push subscription)
  if (process.env.USE_PULL_SUBSCRIPTION === 'true') {
    setupDirectivesSubscriber().catch(console.error);
  }
  
  app.listen(port, () => {
    console.log(`[bsx-coach] listening on port ${port}`);
    console.log(`[Pub/Sub] Directives topic: ${DIRECTIVES_TOPIC}`);
    console.log(`[Pub/Sub] Status topic: ${STATUS_TOPIC}`);
  });

  startDirectiveListener().catch((error) => {
    console.error('[pubsub] failed to start directive listener', error);
  });
}

export default app;

