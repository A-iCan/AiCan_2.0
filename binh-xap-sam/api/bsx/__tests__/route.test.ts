import handler from '../route';

describe('BSX API Route', () => {
  let mockRes: any;

  beforeEach(() => {
    mockRes = {
      statusCode: 200,
      status: jest.fn().mockReturnThis(),
      json: jest.fn().mockReturnThis(),
    };
  });

  it('should return 405 for non-POST requests', async () => {
    const mockReq = {
      method: 'GET',
      body: {},
    };

    await handler(mockReq, mockRes);

    expect(mockRes.status).toHaveBeenCalledWith(405);
    expect(mockRes.json).toHaveBeenCalledWith({
      ok: false,
      error: 'method_not_allowed',
    });
  });

  it('should return 400 for invalid request body', async () => {
    const mockReq = {
      method: 'POST',
      body: {
        cards: ['AS'], // Too few cards
      },
    };

    await handler(mockReq, mockRes);

    expect(mockRes.status).toHaveBeenCalledWith(400);
    expect(mockRes.json).toHaveBeenCalledWith(
      expect.objectContaining({
        ok: false,
        error: 'invalid_request',
      })
    );
  });

  it('should return arrangement for valid 13-card hand', async () => {
    const mockReq = {
      method: 'POST',
      body: {
        cards: ['AS', 'KS', 'QS', 'JS', 'TS', '9S', '8S', '7S', '6S', '5S', '4S', '3S', '2S'],
        variant: '13',
      },
    };

    await handler(mockReq, mockRes);

    expect(mockRes.status).toHaveBeenCalledWith(200);
    expect(mockRes.json).toHaveBeenCalledWith({
      ok: true,
      arrangement: expect.objectContaining({
        top: expect.any(Array),
        middle: expect.any(Array),
        bottom: expect.any(Array),
      }),
    });

    const response = mockRes.json.mock.calls[0][0];
    expect(response.arrangement.top).toHaveLength(3);
    expect(response.arrangement.middle).toHaveLength(5);
    expect(response.arrangement.bottom).toHaveLength(5);
  });

  it('should handle manualCards parameter', async () => {
    const mockReq = {
      method: 'POST',
      body: {
        cards: ['AS', 'KS', 'QS', 'JS', 'TS', '9S', '8S', '7S', '6S', '5S', '4S', '3S', '2S'],
        manualCards: ['AH', 'KH'],
        variant: '13',
      },
    };

    await handler(mockReq, mockRes);

    expect(mockRes.status).toHaveBeenCalledWith(200);
    expect(mockRes.json).toHaveBeenCalledWith({
      ok: true,
      arrangement: expect.any(Object),
    });
  });

  it('should normalize card format', async () => {
    const mockReq = {
      method: 'POST',
      body: {
        cards: ['as', 'ks', 'qs', 'JS', 'TS', '9S', '8S', '7S', '6S', '5S', '4S', '3S', '2S'],
        variant: '13',
      },
    };

    await handler(mockReq, mockRes);

    expect(mockRes.status).toHaveBeenCalledWith(200);
    const response = mockRes.json.mock.calls[0][0];
    // All cards should be normalized to uppercase
    const allCards = [
      ...response.arrangement.top,
      ...response.arrangement.middle,
      ...response.arrangement.bottom,
    ];
    allCards.forEach((card: string) => {
      expect(card).toMatch(/^[2-9TJQKA][CDHS]$/);
    });
  });

  it('should handle 17-card variant', async () => {
    const mockReq = {
      method: 'POST',
      body: {
        cards: [
          'AS', 'KS', 'QS', 'JS', 'TS', '9S', '8S', '7S', '6S', '5S', '4S', '3S', '2S',
          'AH', 'KH', 'QH', 'JH'
        ],
        variant: '17',
      },
    };

    await handler(mockReq, mockRes);

    expect(mockRes.status).toHaveBeenCalledWith(200);
    const response = mockRes.json.mock.calls[0][0];
    expect(response.arrangement).toHaveProperty('extra');
    expect(response.arrangement.extra).toHaveLength(4);
  });

  it('should deduplicate cards', async () => {
    const mockReq = {
      method: 'POST',
      body: {
        cards: ['AS', 'AS', 'AS', 'KS', 'QS', 'JS', 'TS', '9S', '8S', '7S', '6S', '5S', '4S'],
        variant: '13',
      },
    };

    await handler(mockReq, mockRes);

    expect(mockRes.status).toHaveBeenCalledWith(200);
    const response = mockRes.json.mock.calls[0][0];
    const allCards = [
      ...response.arrangement.top,
      ...response.arrangement.middle,
      ...response.arrangement.bottom,
    ];
    // Should only have unique cards
    expect(new Set(allCards).size).toBe(allCards.length);
  });
});
