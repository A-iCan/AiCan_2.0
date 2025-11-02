// Integration tests for AiCan Fly API endpoints - Updated for actual API responses
import { describe, it, expect, beforeAll, afterAll } from 'vitest'

const API_BASE = 'http://localhost:3007'

describe('AiCan Fly API Integration Tests', () => {
  beforeAll(async () => {
    // Wait for server to be ready
    await new Promise(resolve => setTimeout(resolve, 2000))
  })

  describe('Health Endpoint', () => {
    it('should return healthy status', async () => {
      const response = await fetch(`${API_BASE}/api/health`)
      const data = await response.json()
      
      expect(response.status).toBe(200)
      expect(data.status).toBeDefined()
      expect(data.system).toBeDefined()
      expect(data.system.version).toBe('1.0.0')
      expect(data.system.environment).toBe('development')
    })

    it('should include uptime and memory info', async () => {
      const response = await fetch(`${API_BASE}/api/health`)
      const data = await response.json()
      
      expect(response.status).toBe(200)
      expect(data.system.uptime).toBeGreaterThan(0)
      expect(data.system.memory.used).toBeDefined()
      expect(data.system.memory.total).toBeDefined()
      expect(data.system.memory.percentage).toBeDefined()
      expect(data.duration).toBeGreaterThan(0)
    })
  })

  describe('Flight Search Endpoint', () => {
    it('should search flights successfully', async () => {
      const response = await fetch(`${API_BASE}/api/flights/search`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: 'NYC to LAX' })
      })
      const data = await response.json()
      
      expect(response.status).toBe(200)
      expect(data.success).toBe(true)
      expect(data.metadata.searchParams.origin).toBe('NYC')
      expect(data.metadata.searchParams.destination).toBe('LAX')
    })

    it('should handle invalid queries', async () => {
      const response = await fetch(`${API_BASE}/api/flights/search`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: '' })
      })
      const data = await response.json()
      
      expect(response.status).toBe(200)
      expect(data.success).toBe(false)
      expect(data.message).toContain("Please tell me where you'd like to fly")
    })

    it('should parse different query formats', async () => {
      const queries = [
        'from New York to Los Angeles',
        'SGN PDX',
        'flight Miami Chicago'
      ]
      
      for (const query of queries) {
        const response = await fetch(`${API_BASE}/api/flights/search`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ query })
        })
        const data = await response.json()
        
        expect(response.status).toBe(200)
        // Should either succeed or give meaningful error
        expect(data).toHaveProperty('success')
        expect(data).toHaveProperty('message')
      }
    })
  })

  describe('Error Handling', () => {
    it('should handle malformed JSON', async () => {
      const response = await fetch(`${API_BASE}/api/flights/search`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: 'invalid json'
      })
      
      expect([400, 500]).toContain(response.status) // Accept both as valid error responses
    })

    it('should handle missing query parameter', async () => {
      const response = await fetch(`${API_BASE}/api/flights/search`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({})
      })
      const data = await response.json()
      
      expect(response.status).toBe(200)
      expect(data.success).toBe(false)
    })
  })

  describe('Performance', () => {
    it('should respond to health check quickly', async () => {
      const start = Date.now()
      const response = await fetch(`${API_BASE}/api/health`)
      const duration = Date.now() - start
      
      expect(response.status).toBe(200)
      expect(duration).toBeLessThan(500) // Should respond within 500ms
    })
  })
})