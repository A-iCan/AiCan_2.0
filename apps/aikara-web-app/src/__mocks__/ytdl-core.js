
const ytdl = jest.fn((url, options) => {
  const mockStream = {
    on: jest.fn((event, callback) => {
      if (event === 'info') {
        const mockInfo = {
          videoDetails: {
            title: 'Test Video',
            lengthSeconds: '180',
            author: { name: 'Test Author' }
          },
          formats: [{
            itag: 140,
            mimeType: 'audio/mp4',
            audioSampleRate: '44100',
            audioBitrate: 128
          }]
        };
        setTimeout(() => callback(mockInfo), 50);
      } else if (event === 'data') {
        // Simulate streaming audio data
        const chunkSize = 8192;
        let totalSent = 0;
        const totalSize = 1024 * 1024; // 1MB simulated file
        
        const sendChunk = () => {
          if (totalSent < totalSize) {
            callback(Buffer.alloc(chunkSize));
            totalSent += chunkSize;
            setTimeout(sendChunk, 10);
          }
        };
        
        setTimeout(sendChunk, 100);
      } else if (event === 'end') {
        setTimeout(callback, 1000);
      } else if (event === 'error') {
        // Don't automatically trigger errors in tests
      }
    }),
    pipe: jest.fn()
  };
  
  return mockStream;
});

ytdl.getInfo = jest.fn(async (url, options) => {
  return {
    videoDetails: {
      title: 'Test Video',
      lengthSeconds: '180',
      author: { name: 'Test Author' },
      viewCount: '1000000'
    },
    formats: [{
      itag: 140,
      mimeType: 'audio/mp4',
      audioSampleRate: '44100',
      audioBitrate: 128,
      url: 'https://example.com/audio.mp4'
    }]
  };
});

ytdl.validateURL = jest.fn((url) => {
  return url.includes('youtube.com') || url.includes('youtu.be');
});

module.exports = ytdl;
