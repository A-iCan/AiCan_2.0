
// Audio environment setup for tests
import 'jest-environment-jsdom';

// Mock Web Audio API
global.AudioContext = jest.fn(() => ({
  createBuffer: jest.fn(),
  createBufferSource: jest.fn(() => ({
    connect: jest.fn(),
    start: jest.fn(),
    stop: jest.fn()
  })),
  createAnalyser: jest.fn(() => ({
    connect: jest.fn(),
    getFloatFrequencyData: jest.fn(),
    fftSize: 2048
  })),
  createGain: jest.fn(() => ({
    connect: jest.fn(),
    gain: { value: 1 }
  })),
  destination: {},
  sampleRate: 44100,
  currentTime: 0
}));

global.webkitAudioContext = global.AudioContext;

// Mock file system operations for audio files
global.File = jest.fn((parts, name, options) => ({
  name: name || 'test-audio.mp3',
  size: 1024 * 1024, // 1MB
  type: options?.type || 'audio/mpeg',
  arrayBuffer: jest.fn(() => Promise.resolve(new ArrayBuffer(1024 * 1024))),
  stream: jest.fn()
}));

// Mock Blob for audio data
global.Blob = jest.fn((parts, options) => ({
  size: parts?.reduce((sum, part) => sum + (part.length || 0), 0) || 1024,
  type: options?.type || 'audio/mpeg',
  arrayBuffer: jest.fn(() => Promise.resolve(new ArrayBuffer(1024))),
  stream: jest.fn()
}));

// Mock URL.createObjectURL for audio files
global.URL.createObjectURL = jest.fn(() => 'blob:audio-test-url');
global.URL.revokeObjectURL = jest.fn();

// Increase default timeout for audio tests
jest.setTimeout(30000);

// Global test utilities for audio
global.createMockAudioBuffer = (length = 44100, sampleRate = 44100) => {
  return {
    length,
    sampleRate,
    numberOfChannels: 2,
    getChannelData: jest.fn((channel) => new Float32Array(length))
  };
};

global.createMockAudioFile = (name = 'test.mp3', size = 1024 * 1024) => {
  return new File([new ArrayBuffer(size)], name, { type: 'audio/mpeg' });
};

// Cleanup function for test resources
global.cleanupAudioResources = () => {
  // Reset any global audio state
  if (global.audioContexts) {
    global.audioContexts.forEach(ctx => {
      if (ctx.close) ctx.close();
    });
    global.audioContexts.clear();
  }
};

// Track audio contexts for cleanup
global.audioContexts = new Set();

// Note: AudioContext is already mocked above, no need to override

// Note: afterEach cleanup is handled by individual test files as needed
