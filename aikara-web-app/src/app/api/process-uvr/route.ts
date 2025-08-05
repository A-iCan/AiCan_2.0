import { NextRequest, NextResponse } from 'next/server';
import { spawn } from 'child_process';
import path from 'path';
import fs from 'fs';

export async function POST(request: NextRequest) {
  try {
    const { url, quality = 'excellent' } = await request.json();

    if (!url) {
      return NextResponse.json(
        { success: false, error: 'URL is required' },
        { status: 400 }
      );
    }

    // Validate YouTube URL
    const youtubeRegex = /^(https?:\/\/)?(www\.)?(youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/v\/)/;
    if (!youtubeRegex.test(url)) {
      return NextResponse.json(
        { success: false, error: 'Invalid YouTube URL' },
        { status: 400 }
      );
    }

    // Generate unique processing ID
    const processingId = Date.now().toString();
    
    // Return processing started response
    const response = NextResponse.json({
      success: true,
      processingId,
      message: 'UVR processing started',
      estimatedTime: '2-5 minutes'
    });

    // Start background processing (non-blocking)
    processWithUVR(url, processingId, quality);

    return response;

  } catch (error) {
    console.error('UVR processing error:', error);
    return NextResponse.json(
      { success: false, error: 'Failed to start UVR processing' },
      { status: 500 }
    );
  }
}

async function processWithUVR(url: string, processingId: string, quality: string) {
  try {
    // Path to UVR processor
    const processorPath = path.join(process.cwd(), 'src/processors/enhanced-uvr-processor.py');
    
    // Create output directory
    const outputDir = path.join(process.cwd(), 'public/processed', processingId);
    if (!fs.existsSync(outputDir)) {
      fs.mkdirSync(outputDir, { recursive: true });
    }

    // Run UVR processor
    const uvr = spawn('python3', [
      processorPath,
      '--url', url,
      '--output', outputDir,
      '--quality', quality,
      '--format', 'mp4'
    ]);

    uvr.stdout.on('data', (data) => {
      console.log(`UVR stdout: ${data}`);
    });

    uvr.stderr.on('data', (data) => {
      console.error(`UVR stderr: ${data}`);
    });

    uvr.on('close', (code) => {
      console.log(`UVR process exited with code ${code}`);
      
      // Update processing status
      const statusFile = path.join(outputDir, 'status.json');
      const status = {
        processingId,
        status: code === 0 ? 'completed' : 'failed',
        timestamp: new Date().toISOString(),
        files: code === 0 ? {
          karaokeVideo: `/processed/${processingId}/karaoke.mp4`,
          audioOnly: `/processed/${processingId}/karaoke_audio.wav`,
          originalVideo: `/processed/${processingId}/original.mp4`
        } : null,
        error: code !== 0 ? 'UVR processing failed' : null
      };
      
      fs.writeFileSync(statusFile, JSON.stringify(status, null, 2));
    });

  } catch (error) {
    console.error('UVR processing failed:', error);
    
    // Write error status
    const outputDir = path.join(process.cwd(), 'public/processed', processingId);
    const statusFile = path.join(outputDir, 'status.json');
    const status = {
      processingId,
      status: 'failed',
      timestamp: new Date().toISOString(),
      error: error instanceof Error ? error.message : 'Unknown error'
    };
    
    if (!fs.existsSync(outputDir)) {
      fs.mkdirSync(outputDir, { recursive: true });
    }
    fs.writeFileSync(statusFile, JSON.stringify(status, null, 2));
  }
}

// Status check endpoint
export async function GET(request: NextRequest) {
  try {
    const { searchParams } = new URL(request.url);
    const processingId = searchParams.get('id');

    if (!processingId) {
      return NextResponse.json(
        { success: false, error: 'Processing ID required' },
        { status: 400 }
      );
    }

    const statusFile = path.join(process.cwd(), 'public/processed', processingId, 'status.json');
    
    if (!fs.existsSync(statusFile)) {
      return NextResponse.json({
        success: true,
        status: 'processing',
        message: 'UVR processing in progress...'
      });
    }

    const status = JSON.parse(fs.readFileSync(statusFile, 'utf8'));
    return NextResponse.json({
      success: true,
      ...status
    });

  } catch (error) {
    console.error('Status check error:', error);
    return NextResponse.json(
      { success: false, error: 'Failed to check status' },
      { status: 500 }
    );
  }
}