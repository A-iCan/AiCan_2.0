/**
 * CG Relay Endpoint Tests
 * 
 * Unit tests for /api/cg-relay endpoint
 */

import { describe, it, expect, beforeEach, vi } from 'vitest';
import type { Request, Response } from 'express';
import { handleCGRelay, ValidationError, GitHubAPIError } from './cg-relay.js';

// Mock fetch globally
global.fetch = vi.fn();

describe('CG Relay Endpoint', () => {
  let mockReq: Partial<Request>;
  let mockRes: Partial<Response>;
  let mockJson: ReturnType<typeof vi.fn>;
  let mockStatus: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    vi.clearAllMocks();
    process.env.GITHUB_TOKEN = 'test-token';
    process.env.GITHUB_REPO_OWNER = 'A-iCan';
    process.env.GITHUB_REPO_NAME = 'AiCan_2.0';

    mockJson = vi.fn();
    mockStatus = vi.fn().mockReturnValue({ json: mockJson });
    
    mockReq = {
      body: {}
    };
    
    mockRes = {
      status: mockStatus,
      json: mockJson
    };
  });

  describe('Validation', () => {
    it('should reject invalid schema', async () => {
      mockReq.body = {
        schema: 'v2',
        priority: 'P0',
        idempotency_key: 'test-key',
        pointers: ['https://github.com/A-iCan/AiCan_2.0/issues/525']
      };

      await handleCGRelay(mockReq as Request, mockRes as Response);

      expect(mockStatus).toHaveBeenCalledWith(400);
      expect(mockJson).toHaveBeenCalledWith(
        expect.objectContaining({
          success: false,
          error: 'VALIDATION_ERROR'
        })
      );
    });

    it('should reject missing required fields', async () => {
      mockReq.body = {
        schema: 'v3',
        priority: 'P0'
        // Missing idempotency_key and pointers
      };

      await handleCGRelay(mockReq as Request, mockRes as Response);

      expect(mockStatus).toHaveBeenCalledWith(400);
      expect(mockJson).toHaveBeenCalledWith(
        expect.objectContaining({
          success: false,
          error: 'VALIDATION_ERROR'
        })
      );
    });

    it('should reject invalid priority', async () => {
      mockReq.body = {
        schema: 'v3',
        priority: 'P5',
        idempotency_key: 'test-key',
        pointers: ['https://github.com/A-iCan/AiCan_2.0/issues/525']
      };

      await handleCGRelay(mockReq as Request, mockRes as Response);

      expect(mockStatus).toHaveBeenCalledWith(400);
    });

    it('should reject invalid pointers (not URLs)', async () => {
      mockReq.body = {
        schema: 'v3',
        priority: 'P0',
        idempotency_key: 'test-key',
        pointers: ['not-a-url']
      };

      await handleCGRelay(mockReq as Request, mockRes as Response);

      expect(mockStatus).toHaveBeenCalledWith(400);
    });
  });

  describe('GitHub API Integration', () => {
    it('should trigger repository_dispatch on valid request', async () => {
      mockReq.body = {
        schema: 'v3',
        priority: 'P0',
        idempotency_key: 'test-key-123',
        pointers: ['https://github.com/A-iCan/AiCan_2.0/issues/525']
      };

      (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
        ok: true,
        status: 204
      });

      await handleCGRelay(mockReq as Request, mockRes as Response);

      expect(global.fetch).toHaveBeenCalledWith(
        'https://api.github.com/repos/A-iCan/AiCan_2.0/dispatches',
        expect.objectContaining({
          method: 'POST',
          headers: expect.objectContaining({
            'Authorization': 'Bearer test-token',
            'Content-Type': 'application/json'
          }),
          body: JSON.stringify({
            event_type: 'coordination-dispatch',
            client_payload: {
              idempotency_key: 'test-key-123',
              priority: 'P0',
              pointers: ['https://github.com/A-iCan/AiCan_2.0/issues/525'],
              operation: 'cg-relay'
            }
          })
        })
      );

      expect(mockStatus).toHaveBeenCalledWith(200);
      expect(mockJson).toHaveBeenCalledWith(
        expect.objectContaining({
          success: true,
          idempotency_key: 'test-key-123'
        })
      );
    });

    it('should handle GitHub API errors', async () => {
      mockReq.body = {
        schema: 'v3',
        priority: 'P0',
        idempotency_key: 'test-key',
        pointers: ['https://github.com/A-iCan/AiCan_2.0/issues/525']
      };

      (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
        ok: false,
        status: 401,
        statusText: 'Unauthorized',
        json: async () => ({ message: 'Bad credentials' })
      });

      await handleCGRelay(mockReq as Request, mockRes as Response);

      expect(mockStatus).toHaveBeenCalledWith(401);
      expect(mockJson).toHaveBeenCalledWith(
        expect.objectContaining({
          success: false,
          error: 'GITHUB_API_ERROR'
        })
      );
    });

    it('should handle missing GITHUB_TOKEN', async () => {
      delete process.env.GITHUB_TOKEN;

      mockReq.body = {
        schema: 'v3',
        priority: 'P0',
        idempotency_key: 'test-key',
        pointers: ['https://github.com/A-iCan/AiCan_2.0/issues/525']
      };

      await handleCGRelay(mockReq as Request, mockRes as Response);

      expect(mockStatus).toHaveBeenCalledWith(502);
      expect(mockJson).toHaveBeenCalledWith(
        expect.objectContaining({
          success: false,
          error: 'GITHUB_API_ERROR'
        })
      );
    });
  });

  describe('Logging', () => {
    it('should log request with idempotency key', async () => {
      const consoleSpy = vi.spyOn(console, 'log').mockImplementation(() => {});

      mockReq.body = {
        schema: 'v3',
        priority: 'P1',
        idempotency_key: 'log-test-key',
        pointers: ['https://github.com/A-iCan/AiCan_2.0/issues/525']
      };

      (global.fetch as ReturnType<typeof vi.fn>).mockResolvedValueOnce({
        ok: true,
        status: 204
      });

      await handleCGRelay(mockReq as Request, mockRes as Response);

      expect(consoleSpy).toHaveBeenCalledWith(
        expect.stringContaining('cg_relay_request')
      );
      expect(consoleSpy).toHaveBeenCalledWith(
        expect.stringContaining('log-test-key')
      );

      consoleSpy.mockRestore();
    });
  });
});

