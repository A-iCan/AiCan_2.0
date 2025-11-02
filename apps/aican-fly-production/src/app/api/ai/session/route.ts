import { NextRequest, NextResponse } from 'next/server';
import { v4 as uuidv4 } from 'uuid';

// Session management for AI conversations
const sessions = new Map<string, {
  id: string;
  createdAt: Date;
  lastActive: Date;
  context: any;
  messageHistory: any[];
}>();

export async function POST(request: NextRequest) {
  try {
    const sessionId = uuidv4();
    const now = new Date();

    // Create new session
    const session = {
      id: sessionId,
      createdAt: now,
      lastActive: now,
      context: {
        lane: 'communication',
        model: 'claude-opus-4.1',
        intent: 'flight-search'
      },
      messageHistory: []
    };

    sessions.set(sessionId, session);

    return NextResponse.json({
      sessionId,
      message: 'Session initialized successfully'
    });

  } catch (error) {
    console.error('Session creation error:', error);
    return NextResponse.json(
      { error: 'Failed to create session' }, 
      { status: 500 }
    );
  }
}

export async function GET(request: NextRequest) {
  try {
    const { searchParams } = new URL(request.url);
    const sessionId = searchParams.get('sessionId');

    if (!sessionId) {
      return NextResponse.json({ error: 'Session ID required' }, { status: 400 });
    }

    const session = sessions.get(sessionId);
    if (!session) {
      return NextResponse.json({ error: 'Session not found' }, { status: 404 });
    }

    // Update last active
    session.lastActive = new Date();
    sessions.set(sessionId, session);

    return NextResponse.json({
      sessionId: session.id,
      createdAt: session.createdAt,
      lastActive: session.lastActive,
      messageCount: session.messageHistory.length
    });

  } catch (error) {
    console.error('Session retrieval error:', error);
    return NextResponse.json(
      { error: 'Failed to retrieve session' }, 
      { status: 500 }
    );
  }
}

export async function DELETE(request: NextRequest) {
  try {
    const { searchParams } = new URL(request.url);
    const sessionId = searchParams.get('sessionId');

    if (!sessionId) {
      return NextResponse.json({ error: 'Session ID required' }, { status: 400 });
    }

    const deleted = sessions.delete(sessionId);
    
    if (!deleted) {
      return NextResponse.json({ error: 'Session not found' }, { status: 404 });
    }

    return NextResponse.json({
      message: 'Session deleted successfully',
      sessionId
    });

  } catch (error) {
    console.error('Session deletion error:', error);
    return NextResponse.json(
      { error: 'Failed to delete session' }, 
      { status: 500 }
    );
  }
}

// Cleanup old sessions (called periodically)
export function cleanupSessions() {
  const now = new Date();
  const maxAge = 24 * 60 * 60 * 1000; // 24 hours

  for (const [sessionId, session] of sessions.entries()) {
    if (now.getTime() - session.lastActive.getTime() > maxAge) {
      sessions.delete(sessionId);
    }
  }
}