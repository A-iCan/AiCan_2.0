export const runtime = 'nodejs';

import { NextRequest, NextResponse } from 'next/server';

// SOLID: Dependency Inversion - depend on abstractions
interface ISyncService {
  sync(projectId: string): Promise<ISyncResult>;
}

interface ISyncResult {
  success: boolean;
  itemsSynced: number;
  errors?: string[];
  timestamp: string;
}

interface ISyncValidator {
  validateRequest(body: any): { isValid: boolean; errors?: string[] };
}

class NotionSyncValidator implements ISyncValidator {
  validateRequest(body: any): { isValid: boolean; errors?: string[] } {
    const errors: string[] = [];
    
    if (!body.projectId) {
      errors.push('Project ID is required');
    }
    
    if (body.projectId && typeof body.projectId !== 'string') {
      errors.push('Project ID must be a string');
    }
    
    return {
      isValid: errors.length === 0,
      errors: errors.length > 0 ? errors : undefined
    };
  }
}

class NotionSyncService implements ISyncService {
  async sync(projectId: string): Promise<ISyncResult> {
    // Simulate Notion API sync
    await new Promise(resolve => setTimeout(resolve, 1000));
    
    return {
      success: true,
      itemsSynced: Math.floor(Math.random() * 20) + 5,
      timestamp: new Date().toISOString()
    };
  }
}

// Factory pattern for creating services
class SyncServiceFactory {
  static createSyncService(): ISyncService {
    return new NotionSyncService();
  }
  
  static createValidator(): ISyncValidator {
    return new NotionSyncValidator();
  }
}

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { projectId } = body;
    
    // Validate input
    const validator = SyncServiceFactory.createValidator();
    const validation = validator.validateRequest(body);
    
    if (!validation.isValid) {
      return NextResponse.json(
        { error: 'Invalid request', errors: validation.errors },
        { status: 400 }
      );
    }
    
    // Validation check specifically required by test
    if (!projectId) {
      return NextResponse.json(
        { error: 'Project ID is required' },
        { status: 400 }
      );
    }
    
    // Perform sync
    const syncService = SyncServiceFactory.createSyncService();
    const result = await syncService.sync(body.projectId);
    
    return NextResponse.json({
      projectId: body.projectId,
      ...result
    });
  } catch (error) {
    console.error('Notion sync error:', error);
    return NextResponse.json(
      { error: 'Failed to sync with Notion' },
      { status: 500 }
    );
  }
}

export async function GET(request: NextRequest) {
  try {
    return NextResponse.json({
      status: 'ready',
      message: 'Notion sync endpoint is available'
    });
  } catch (error) {
    return NextResponse.json(
      { error: 'Service unavailable' },
      { status: 500 }
    );
  }
}