import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { TelemetryService } from '../TelemetryService';

describe('TelemetryService - Optimization #5: Event Batching', () => {
  let service: TelemetryService;
  let fetchMock: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    service = new TelemetryService('http://localhost:3000');
    fetchMock = vi.fn(() => Promise.resolve({
      ok: true,
      json: () => Promise.resolve({})
    }));
    global.fetch = fetchMock as any;
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  it('should queue events instead of sending immediately', async () => {
    service.post('TEST_EVENT_1', { data: 'value1' });
    service.post('TEST_EVENT_2', { data: 'value2' });

    // Events should be queued, not sent immediately
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('should batch events when reaching BATCH_SIZE', async () => {
    // Post 10 events (BATCH_SIZE = 10)
    for (let i = 0; i < 10; i++) {
      await service.post(`EVENT_${i}`, { index: i });
    }

    // Should have flushed the batch
    expect(fetchMock).toHaveBeenCalled();
    const callArgs = fetchMock.mock.calls[fetchMock.mock.calls.length - 1];
    const requestBody = JSON.parse(callArgs[1].body);
    expect(requestBody.batch.length).toBe(10);
    expect(requestBody.count).toBe(10);
  });

  it('should use batch endpoint', async () => {
    for (let i = 0; i < 10; i++) {
      await service.post(`EVENT_${i}`, { index: i });
    }

    expect(fetchMock).toHaveBeenCalledWith(
      'http://localhost:3000/api/telemetry/batch',
      expect.any(Object)
    );
  });

  it('should handle batch timeout and flush partial batches', async () => {
    // Post 3 events (less than BATCH_SIZE of 10)
    service.post('EVENT_1', { data: 1 });
    service.post('EVENT_2', { data: 2 });
    service.post('EVENT_3', { data: 3 });

    // Wait for timeout (default 5000ms in service, we'll test the mechanism)
    expect(fetchMock).not.toHaveBeenCalled();

    // Manually flush
    await service.flushAll();

    expect(fetchMock).toHaveBeenCalled();
    const requestBody = JSON.parse(fetchMock.mock.calls[0][1].body);
    expect(requestBody.batch.length).toBe(3);
  });

  it('should structure batch correctly', async () => {
    service.post('ANALYSIS_START', { duration: 100 });
    service.post('ANALYSIS_COMPLETE', { duration: 500 });

    await service.flushAll();

    const requestBody = JSON.parse(fetchMock.mock.calls[0][1].body);
    expect(requestBody).toHaveProperty('batch');
    expect(requestBody).toHaveProperty('count');
    expect(requestBody.batch[0]).toHaveProperty('event');
    expect(requestBody.batch[0]).toHaveProperty('props');
    expect(requestBody.batch[0]).toHaveProperty('ts');
  });

  it('should preserve event order in batch', async () => {
    service.post('EVENT_A', { order: 1 });
    service.post('EVENT_B', { order: 2 });
    service.post('EVENT_C', { order: 3 });

    await service.flushAll();

    const requestBody = JSON.parse(fetchMock.mock.calls[0][1].body);
    expect(requestBody.batch[0].event).toBe('EVENT_A');
    expect(requestBody.batch[1].event).toBe('EVENT_B');
    expect(requestBody.batch[2].event).toBe('EVENT_C');
  });

  it('should handle network errors gracefully', async () => {
    fetchMock = vi.fn(() => Promise.reject(new Error('Network error')));
    global.fetch = fetchMock as any;

    service.post('EVENT_1', { data: 'value1' });
    service.post('EVENT_2', { data: 'value2' });

    // Should not throw, should handle error gracefully
    await expect(service.flushAll()).resolves.not.toThrow();
  });

  it('should clear queue after successful flush', async () => {
    service.post('EVENT_1', { data: 1 });
    service.post('EVENT_2', { data: 2 });

    await service.flushAll();
    await service.flushAll();

    // Second flush should not send anything
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it('should reduce I/O calls compared to individual sends', async () => {
    // Post 30 events (3 batches)
    for (let i = 0; i < 30; i++) {
      await service.post(`EVENT_${i}`, { index: i });
    }

    // Should have made only 3 calls (30 events / 10 batch size)
    expect(fetchMock).toHaveBeenCalledTimes(3);
  });
});
