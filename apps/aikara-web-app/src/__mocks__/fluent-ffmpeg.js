
module.exports = function ffmpeg(input) {
  const mockFFmpeg = {
    inputOptions: jest.fn().mockReturnThis(),
    outputOptions: jest.fn().mockReturnThis(), 
    audioCodec: jest.fn().mockReturnThis(),
    audioBitrate: jest.fn().mockReturnThis(),
    audioChannels: jest.fn().mockReturnThis(),
    audioFrequency: jest.fn().mockReturnThis(),
    format: jest.fn().mockReturnThis(),
    output: jest.fn().mockReturnThis(),
    on: jest.fn((event, callback) => {
      // Simulate async completion
      if (event === 'end') {
        setTimeout(callback, 100);
      }
      return mockFFmpeg;
    }),
    run: jest.fn(),
    // Audio processing simulation
    pipe: jest.fn(() => {
      const mockStream = {
        on: jest.fn((event, callback) => {
          if (event === 'data') {
            // Simulate audio data chunks
            setTimeout(() => callback(Buffer.alloc(4096)), 10);
          } else if (event === 'end') {
            setTimeout(callback, 100);
          }
        }),
        pipe: jest.fn()
      };
      return mockStream;
    })
  };
  
  return mockFFmpeg;
};

// Mock ffprobe
module.exports.ffprobe = jest.fn((input, callback) => {
  // Simulate audio metadata
  const mockMetadata = {
    format: {
      duration: '180.123',
      bit_rate: '320000',
      format_name: 'mp3'
    },
    streams: [{
      codec_type: 'audio',
      codec_name: 'mp3',
      sample_rate: '44100',
      channels: 2,
      duration: '180.123'
    }]
  };
  
  setTimeout(() => callback(null, mockMetadata), 50);
});
