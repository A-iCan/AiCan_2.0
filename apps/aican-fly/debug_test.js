const handler = require('./index.js');

async function debugTest() {
  const mockReq = {
    method: 'POST',
    url: '/checkout',
    query: {},
    headers: {
      origin: 'https://test.vercel.app',
      host: 'test.vercel.app'
    }
  };

  const mockRes = {
    status: jest.fn().mockReturnThis(),
    json: jest.fn().mockReturnThis(),
    send: jest.fn().mockReturnThis(),
    end: jest.fn().mockReturnThis(),
    setHeader: jest.fn().mockReturnThis(),
  };

  console.log('Testing endpoint:', mockReq.method, mockReq.url);
  
  await handler(mockReq, mockRes);
  
  console.log('Status called:', mockRes.status.mock.calls);
  console.log('JSON called:', mockRes.json.mock.calls);
  console.log('Send called:', mockRes.send.mock.calls);
  console.log('End called:', mockRes.end.mock.calls);
}

debugTest().catch(console.error);