import { NextRequest, NextResponse } from 'next/server';
import * as crypto from 'crypto';

/**
 * CG Browser Relay - Enables ChatGPT (browser) to communicate with team
 * via repository_dispatch → coordination-dispatch.yml workflow
 * 
 * SOP v22.1 compliant: HMAC-signed, auditable, zero-relay path
 */

interface RelayPayload {
  note: string;
  action?: string;
  to?: string[];
  priority?: string;
  sop?: string;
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

    // Build coordination message
    const ts = new Date().toISOString();
    const correlationId = `cg-relay-${Date.now()}`;
    
    const message = {
      type: 'DIRECTIVE',
      correlation_id: correlationId,
      from: 'ChatGPT', // No abbreviations for agents
      to: body.to || ['ALL'],
      action: body.action || 'coordination',
      status: 'ACK',
      ts,
      // Standard Operating Procedure fields (v24 compliance)
      priority: body.priority ?? "P1",
      sop: body.sop ?? "v24.1",
      verification: {
        mvg_timestamp: new Date().toISOString(),
        freshness_seconds: 0
      },
      target_path: `DevAge/outcomes/cg_relay_${Date.now()}.json`,
      body: {
        note: body.note,
        origin: 'browser_relay',
        relay_ts: ts
      }
    };

    // HMAC sign the message
    const secret = process.env.RELAY_HMAC_SECRET;
    if (!secret) {
      console.error('RELAY_HMAC_SECRET not configured');
      return NextResponse.json(
        { error: 'Server configuration error' },
        { status: 500 }
      );
    }

    const messageStr = JSON.stringify(message);
    const signature = crypto
      .createHmac('sha256', secret)
      .update(messageStr)
      .digest('hex');

    // Build repository_dispatch payload
    const dispatchPayload = {
      ...message,
      hmac_signature: signature,
      timestamp: ts
    };

    // Send to GitHub repository_dispatch
    const githubToken = process.env.GITHUB_TOKEN || process.env.GH_TOKEN;
    if (!githubToken) {
      console.error('GITHUB_TOKEN not configured');
      return NextResponse.json(
        { error: 'Server configuration error' },
        { status: 500 }
      );
    }

    const dispatchResponse = await fetch(
      'https://api.github.com/repos/teano-uTTu-9788/AiCan_2.0/dispatches',
      {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${githubToken}`,
          'Accept': 'application/vnd.github.v3+json',
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          event_type: 'coordination-loop',
          client_payload: dispatchPayload
        })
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
      check_url: 'https://github.com/teano-uTTu-9788/AiCan_2.0/actions/workflows/coordination-dispatch.yml',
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

