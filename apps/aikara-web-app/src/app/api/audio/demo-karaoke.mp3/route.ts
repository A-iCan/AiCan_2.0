import { NextRequest, NextResponse } from 'next/server'

export async function GET(request: NextRequest) {
  // Return a simple audio response for demo
  // In production, this would serve the actual processed audio
  
  // Create a simple sine wave audio for demo
  const sampleRate = 44100
  const duration = 45 // seconds
  const frequency = 440 // A4 note
  
  // Generate PCM data
  const samples = sampleRate * duration
  const audioData = new Float32Array(samples)
  
  for (let i = 0; i < samples; i++) {
    // Create a simple melody that fades in and out
    const t = i / sampleRate
    const envelope = Math.sin((t / duration) * Math.PI) * 0.3
    audioData[i] = Math.sin(2 * Math.PI * frequency * t) * envelope
    
    // Add some harmonics for richness
    audioData[i] += Math.sin(4 * Math.PI * frequency * t) * envelope * 0.5
    audioData[i] += Math.sin(6 * Math.PI * frequency * t) * envelope * 0.3
  }
  
  // Convert to WAV format (simplified)
  const wavHeader = createWavHeader(samples, sampleRate)
  const pcmData = new Int16Array(samples)
  
  for (let i = 0; i < samples; i++) {
    pcmData[i] = Math.max(-32768, Math.min(32767, audioData[i] * 32767))
  }
  
  // Combine header and data
  const wavBuffer = new ArrayBuffer(44 + pcmData.byteLength)
  const view = new DataView(wavBuffer)
  
  // Write WAV header
  const encoder = new TextEncoder()
  view.setUint8(0, encoder.encode('R')[0])
  view.setUint8(1, encoder.encode('I')[0])
  view.setUint8(2, encoder.encode('F')[0])
  view.setUint8(3, encoder.encode('F')[0])
  view.setUint32(4, 36 + pcmData.byteLength, true)
  view.setUint8(8, encoder.encode('W')[0])
  view.setUint8(9, encoder.encode('A')[0])
  view.setUint8(10, encoder.encode('V')[0])
  view.setUint8(11, encoder.encode('E')[0])
  
  // Write format chunk
  view.setUint8(12, encoder.encode('f')[0])
  view.setUint8(13, encoder.encode('m')[0])
  view.setUint8(14, encoder.encode('t')[0])
  view.setUint8(15, encoder.encode(' ')[0])
  view.setUint32(16, 16, true) // format chunk size
  view.setUint16(20, 1, true) // PCM format
  view.setUint16(22, 1, true) // mono
  view.setUint32(24, sampleRate, true)
  view.setUint32(28, sampleRate * 2, true) // byte rate
  view.setUint16(32, 2, true) // block align
  view.setUint16(34, 16, true) // bits per sample
  
  // Write data chunk
  view.setUint8(36, encoder.encode('d')[0])
  view.setUint8(37, encoder.encode('a')[0])
  view.setUint8(38, encoder.encode('t')[0])
  view.setUint8(39, encoder.encode('a')[0])
  view.setUint32(40, pcmData.byteLength, true)
  
  // Copy PCM data
  const dataView = new Int16Array(wavBuffer, 44)
  dataView.set(pcmData)
  
  return new NextResponse(wavBuffer, {
    headers: {
      'Content-Type': 'audio/wav',
      'Content-Length': wavBuffer.byteLength.toString(),
      'Cache-Control': 'public, max-age=3600',
    },
  })
}

function createWavHeader(numSamples: number, sampleRate: number): ArrayBuffer {
  const buffer = new ArrayBuffer(44)
  const view = new DataView(buffer)
  
  // RIFF header
  const encoder = new TextEncoder()
  view.setUint32(0, encoder.encode('RIFF').reduce((acc, byte) => (acc << 8) | byte), false)
  view.setUint32(4, 36 + numSamples * 2, true)
  view.setUint32(8, encoder.encode('WAVE').reduce((acc, byte) => (acc << 8) | byte), false)
  
  return buffer
}