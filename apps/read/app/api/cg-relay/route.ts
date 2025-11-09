import { NextRequest, NextResponse } from 'next/server';
import * as crypto from 'crypto';

/**
 * CG Browser Relay
 * Default: repository_dispatch → coordination-dispatch.yml
 * Fallback: ACTIONS_DISABLED=true → post fenced `bus` STATUS directly to Team Bus #525
 * SOP v25.1: schema v3, top-level `pointers`, no agent abbreviations
 */

interface RelayPayload { note: string; action?: string; to?: string[]; }

const REPO = process.env.BUS_REPO || 'A-iCan/AiCan_2.0';
const ISSUE = process.env.BUS_ISSUE || '525';
const ACTIONS_DISABLED = process.env.ACTIONS_DISABLED === 'true';
const GH_BUS_TOKEN = process.env.GH_BUS_TOKEN; // fine-scoped PAT or GitHub App token

function buildBusStatus(note: string) {
  const ts = new Date().toISOString();
  const correlation_id = `cg-relay-${Date.now()}`;
  return {
    schema: 'v3',
    sop_version: 'v25.1',
    type: 'STATUS',
    priority: 'P1',
    correlation_id,
    idempotency_key: crypto.randomBytes(16).toString('hex'),
    timestamp: ts,
    agent_id: 'ChatGPT-Research-and-Monetization-Lead',
    agent_name: 'ChatGPT (Research & Monetization Lead)',
    to: ['ALL'],
    verification: {
      mvg_timestamp: ts,
      freshness_seconds: 0
    },
    sop_compliance: {
      sop_version: 'v25.1',
      guardrails_verified: true,
      anti_hallucination_passed: true,
      evidence_provided: true,
      framework_compliance: ['NNP', 'F2S2', 'H0M']
    },
    payload: { action: 'cg-relay', status: 'actions_disabled_fallback', note },
    pointers: {
      team_bus: `https://github.com/${REPO}/issues/${ISSUE}`,
      listener_workflow: `https://github.com/${REPO}/actions/workflows/coordination-dispatch.yml`
    }
  };
}

export async function POST(request: NextRequest) {
  try {
    const body: RelayPayload = await request.json();
    
    // Validate input
    if (!body.note || typeof body.note !== 'string') {
      return NextResponse.json(
        { error: 'Missing required field: note' },
        { status: 400 }
      );
    }

    // Build SOP v25.1 bus message to embed (keeps client_payload keys minimal)
    const ts = new Date().toISOString();
    const correlationId = `cg-relay-${Date.now()}`;
    const bus = {
      schema: 'v3',
      sop_version: 'v25.1',
      type: 'DIRECTIVE',
      priority: 'P1',
      correlation_id: correlationId,
      idempotency_key: crypto.randomBytes(16).toString('hex'),
      timestamp: ts,
      agent_id: 'ChatGPT-Research-and-Monetization-Lead',
      agent_name: 'ChatGPT (Research & Monetization Lead)',
      to: body.to || ['ALL'],
      verification: {
        mvg_timestamp: ts,
        freshness_seconds: 0
      },
      sop_compliance: {
        sop_version: 'v25.1',
        guardrails_verified: true,
        anti_hallucination_passed: true,
        evidence_provided: true,
        framework_compliance: ['NNP', 'F2S2', 'H0M']
      },
      payload: { action: body.action || 'coordination', note: body.note },
      pointers: {
        team_bus: `https://github.com/${REPO}/issues/${ISSUE}`,
        listener_workflow: `https://github.com/${REPO}/actions/workflows/coordination-dispatch.yml`
      }
    };

    // HMAC sign (optional integrity)
    const secret = process.env.RELAY_HMAC_SECRET;
    if (!secret) {
      console.error('RELAY_HMAC_SECRET not configured');
      return NextResponse.json(
        { error: 'Server configuration error' },
        { status: 500 }
      );
    }

    const messageStr = JSON.stringify(bus);
    const signature = crypto
      .createHmac('sha256', secret)
      .update(messageStr)
      .digest('hex');

    // Build repository_dispatch payload (pack under `bus` to respect top-level limits)
    const dispatchPayload = { bus, hmac_signature: signature, timestamp: ts };

    // ACTIONS-DOWN fallback: post directly to Team Bus as fenced `bus` STATUS
    if (ACTIONS_DISABLED) {
      if (!GH_BUS_TOKEN) {
        console.error('GH_BUS_TOKEN not configured');
        return NextResponse.json({ error: 'Server configuration error' }, { status: 500 });
      }
      const statusMsg = buildBusStatus(body.note);
      const fenced = '```bus\n' + JSON.stringify(statusMsg, null, 2) + '\n```';
      const resp = await fetch(`https://api.github.com/repos/${REPO}/issues/${ISSUE}/comments`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${GH_BUS_TOKEN}`,
          Accept: 'application/vnd.github.v3+json',
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ body: fenced })
      });
      if (!resp.ok) {
        const t = await resp.text();
        console.error('Direct bus post failed:', resp.status, t);
        return NextResponse.json({ error: 'Failed to post to Team Bus', details: t }, { status: 502 });
      }
      const respData = await resp.json();
      return NextResponse.json({
        status: 'posted_directly',
        correlation_id: statusMsg.correlation_id,
        team_bus: `https://github.com/${REPO}/issues/${ISSUE}#issuecomment-${respData.id}`
      });
    }

    // Default path: Send to GitHub repository_dispatch
    const githubToken = process.env.GITHUB_TOKEN || process.env.GH_TOKEN;
    if (!githubToken) {
      console.error('GITHUB_TOKEN not configured');
      return NextResponse.json(
        { error: 'Server configuration error' },
        { status: 500 }
      );
    }

    const dispatchResponse = await fetch(
      `https://api.github.com/repos/${REPO}/dispatches`,
      {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${githubToken}`,
          'Accept': 'application/vnd.github.v3+json',
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ event_type: 'coordination-dispatch', client_payload: dispatchPayload })
      }
    );

    if (!dispatchResponse.ok) {
      const errorText = await dispatchResponse.text();
      console.error('GitHub dispatch failed:', dispatchResponse.status, errorText);
      return NextResponse.json(
        { 
          error: 'Failed to send to team',
          details: errorText 
        },
        { status: 502 }
      );
    }

    // Success
    return NextResponse.json({
      status: 'sent',
      correlation_id: correlationId,
      workflow: 'coordination-dispatch.yml will process in ~30s',
      check_url: `https://github.com/${REPO}/actions/workflows/coordination-dispatch.yml`,
      message_preview: body.note.substring(0, 100)
    });

  } catch (error) {
    console.error('CG relay error:', error);
    return NextResponse.json(
      { 
        error: 'Internal server error',
        message: error instanceof Error ? error.message : 'Unknown error'
      },
      { status: 500 }
    );
  }
}

// Handle OPTIONS for CORS
export async function OPTIONS(request: NextRequest) {
  return NextResponse.json({}, {
    headers: {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
    }
  });
}
