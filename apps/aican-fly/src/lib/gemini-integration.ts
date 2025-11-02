/**
 * Enhanced Gemini AI Integration with security and rate limiting
 * Implements enterprise-grade AI request handling for AiCan Fly
 */

import { GoogleGenerativeAI, HarmCategory, HarmBlockThreshold } from '@google/generative-ai'
import { monitoring } from './monitoring'

interface AIRequest {
  prompt: string
  context?: string
  maxTokens?: number
  temperature?: number
  userId?: string
  sessionId?: string
}

interface AIResponse {
  content: string
  tokensUsed: number
  model: string
  timestamp: string
  cached: boolean
  processingTime: number
}

interface RateLimitInfo {
  requests: number
  tokens: number
  windowStart: number
  resetTime: number
}

interface CacheEntry {
  prompt: string
  response: AIResponse
  timestamp: number
  ttl: number
}

class GeminiAIService {
  private genAI: GoogleGenerativeAI | null = null
  private model: any = null
  private rateLimits: Map<string, RateLimitInfo> = new Map()
  private cache: Map<string, CacheEntry> = new Map()
  
  // Configuration
  private readonly config = {
    // Rate limiting (free tier: 5 RPM, paid tiers higher)
    maxRequestsPerMinute: process.env.NODE_ENV === 'production' ? 60 : 5,
    maxTokensPerMinute: process.env.NODE_ENV === 'production' ? 100000 : 5000,
    
    // Caching
    defaultCacheTTL: 15 * 60 * 1000, // 15 minutes
    maxCacheSize: 1000,
    
    // Request defaults
    defaultMaxTokens: 1000,
    defaultTemperature: 0.7,
    
    // Security
    maxPromptLength: 10000,
    blockedPatterns: [
      /personal\s+identif/i,
      /social\s+security/i,
      /credit\s+card/i,
      /password/i
    ]
  }

  constructor() {
    this.initializeAI()
    
    // Cleanup cache and rate limits every 5 minutes
    setInterval(() => {
      this.cleanupCache()
      this.cleanupRateLimits()
    }, 5 * 60 * 1000)
  }

  private initializeAI() {
    const apiKey = process.env.GOOGLE_AI_API_KEY
    
    if (!apiKey) {
      monitoring.warn('Gemini AI API key not configured')
      return
    }

    try {
      this.genAI = new GoogleGenerativeAI(apiKey)
      this.model = this.genAI.getGenerativeModel({ 
        model: "gemini-1.5-flash",
        generationConfig: {
          temperature: this.config.defaultTemperature,
          topK: 1,
          topP: 1,
          maxOutputTokens: this.config.defaultMaxTokens,
        },
        safetySettings: [
          {
            category: HarmCategory.HARM_CATEGORY_HARASSMENT,
            threshold: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
          },
          {
            category: HarmCategory.HARM_CATEGORY_HATE_SPEECH, 
            threshold: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
          },
          {
            category: HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
            threshold: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
          },
          {
            category: HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
            threshold: HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE
          }
        ]
      })
      
      monitoring.info('Gemini AI initialized successfully', {
        model: 'gemini-1.5-flash',
        safety_settings: 'enabled'
      })
      
    } catch (error) {
      monitoring.error('Failed to initialize Gemini AI', error as Error)
    }
  }

  // Rate limiting implementation
  private checkRateLimit(userId: string): { allowed: boolean; resetTime?: number } {
    const now = Date.now()
    const windowDuration = 60 * 1000 // 1 minute
    
    let userLimits = this.rateLimits.get(userId)
    
    if (!userLimits || now - userLimits.windowStart >= windowDuration) {
      // Reset window
      userLimits = {
        requests: 0,
        tokens: 0,
        windowStart: now,
        resetTime: now + windowDuration
      }
      this.rateLimits.set(userId, userLimits)
    }
    
    // Check limits
    if (userLimits.requests >= this.config.maxRequestsPerMinute) {
      monitoring.recordSecurityEvent({
        type: 'rate_limit_exceeded',
        severity: 'medium',
        ip: 'unknown',
        userAgent: 'ai-service',
        details: {
          user_id: userId,
          requests: userLimits.requests,
          limit: this.config.maxRequestsPerMinute,
          service: 'gemini-ai'
        }
      })
      
      return { allowed: false, resetTime: userLimits.resetTime }
    }
    
    return { allowed: true }
  }

  private updateRateLimit(userId: string, tokensUsed: number) {
    const userLimits = this.rateLimits.get(userId)
    if (userLimits) {
      userLimits.requests += 1
      userLimits.tokens += tokensUsed
    }
  }

  // Content security validation
  private validateContent(prompt: string): { valid: boolean; reason?: string } {
    // Check prompt length
    if (prompt.length > this.config.maxPromptLength) {
      return { valid: false, reason: 'Prompt too long' }
    }
    
    // Check for blocked patterns
    for (const pattern of this.config.blockedPatterns) {
      if (pattern.test(prompt)) {
        return { valid: false, reason: 'Contains potentially sensitive information' }
      }
    }
    
    return { valid: true }
  }

  // Cache management
  private getCacheKey(prompt: string, context?: string): string {
    const content = prompt + (context || '')
    return Buffer.from(content).toString('base64').substring(0, 64)
  }

  private getCachedResponse(cacheKey: string): AIResponse | null {
    const entry = this.cache.get(cacheKey)
    
    if (!entry) {
      return null
    }
    
    // Check TTL
    if (Date.now() - entry.timestamp > entry.ttl) {
      this.cache.delete(cacheKey)
      return null
    }
    
    // Update response to indicate it was cached
    return {
      ...entry.response,
      cached: true,
      processingTime: 0
    }
  }

  private setCachedResponse(cacheKey: string, response: AIResponse, ttl?: number) {
    // Manage cache size
    if (this.cache.size >= this.config.maxCacheSize) {
      // Remove oldest entries (simple FIFO)
      const oldestKey = this.cache.keys().next().value
      if (oldestKey) {
        this.cache.delete(oldestKey)
      }
    }
    
    this.cache.set(cacheKey, {
      prompt: cacheKey,
      response: { ...response, cached: false },
      timestamp: Date.now(),
      ttl: ttl || this.config.defaultCacheTTL
    })
  }

  // Main AI request method
  async generateContent(request: AIRequest): Promise<AIResponse> {
    const startTime = Date.now()
    const userId = request.userId || 'anonymous'
    
    // Validate AI service availability
    if (!this.model) {
      throw new Error('Gemini AI service not available')
    }
    
    // Validate content
    const validation = this.validateContent(request.prompt)
    if (!validation.valid) {
      monitoring.recordSecurityEvent({
        type: 'suspicious_activity',
        severity: 'medium',
        ip: 'unknown',
        userAgent: 'ai-service',
        details: {
          user_id: userId,
          reason: validation.reason,
          prompt_length: request.prompt.length
        }
      })
      
      throw new Error(`Content validation failed: ${validation.reason}`)
    }
    
    // Check rate limits
    const rateLimitCheck = this.checkRateLimit(userId)
    if (!rateLimitCheck.allowed) {
      const resetIn = Math.ceil((rateLimitCheck.resetTime! - Date.now()) / 1000)
      throw new Error(`Rate limit exceeded. Try again in ${resetIn} seconds`)
    }
    
    // Check cache
    const cacheKey = this.getCacheKey(request.prompt, request.context)
    const cachedResponse = this.getCachedResponse(cacheKey)
    if (cachedResponse) {
      monitoring.recordMetric('ai_cache_hits', 1, 'count')
      return cachedResponse
    }
    
    try {
      // Prepare prompt with context
      let fullPrompt = request.prompt
      if (request.context) {
        fullPrompt = `Context: ${request.context}\n\nPrompt: ${request.prompt}`
      }
      
      // Make API request
      const result = await this.model.generateContent(fullPrompt)
      const responseText = result.response.text()
      
      // Estimate tokens used (rough approximation)
      const tokensUsed = Math.ceil((fullPrompt.length + responseText.length) / 4)
      
      const aiResponse: AIResponse = {
        content: responseText,
        tokensUsed,
        model: 'gemini-1.5-flash',
        timestamp: new Date().toISOString(),
        cached: false,
        processingTime: Date.now() - startTime
      }
      
      // Update rate limits
      this.updateRateLimit(userId, tokensUsed)
      
      // Cache response
      this.setCachedResponse(cacheKey, aiResponse)
      
      // Log successful request
      monitoring.info('AI content generated successfully', {
        user_id: userId,
        tokens_used: tokensUsed,
        processing_time: aiResponse.processingTime,
        prompt_length: request.prompt.length,
        response_length: responseText.length
      })
      
      // Record metrics
      monitoring.recordAIRequest('gemini', aiResponse.processingTime, tokensUsed)
      monitoring.recordMetric('ai_requests_successful', 1, 'count')
      
      return aiResponse
      
    } catch (error) {
      monitoring.error('AI content generation failed', error as Error, {
        user_id: userId,
        prompt_length: request.prompt.length,
        processing_time: Date.now() - startTime
      })
      
      monitoring.recordMetric('ai_requests_failed', 1, 'count')
      
      // Check if it's a rate limit error from Google
      if (error instanceof Error && error.message.includes('rate limit')) {
        throw new Error('API rate limit exceeded. Please try again later.')
      }
      
      throw error
    }
  }

  // Specialized methods for common use cases
  async generateProjectIdeas(description: string, userId?: string): Promise<AIResponse> {
    const prompt = `Based on the following project description, generate 5 creative and feasible AI-powered app ideas with brief explanations:

Description: ${description}

Please format as:
1. **App Name**: Brief description and key features
2. **App Name**: Brief description and key features
...

Focus on apps that can be built in 24 hours using modern web technologies.`

    return this.generateContent({
      prompt,
      userId: userId || 'project-generator',
      temperature: 0.8,
      maxTokens: 1500
    })
  }

  async generateCode(description: string, language: string, userId?: string): Promise<AIResponse> {
    const prompt = `Generate ${language} code for the following requirement:

${description}

Requirements:
- Follow best practices and SOLID principles
- Include proper error handling
- Add comments explaining key parts
- Make it production-ready

Please provide clean, well-structured code.`

    return this.generateContent({
      prompt,
      context: `Code generation in ${language}`,
      userId: userId || 'code-generator',
      temperature: 0.3,
      maxTokens: 2000
    })
  }

  // Service status and metrics
  getServiceStatus() {
    return {
      available: !!this.model,
      active_users: this.rateLimits.size,
      cache_size: this.cache.size,
      cache_hit_ratio: this.calculateCacheHitRatio(),
      rate_limits: {
        max_rpm: this.config.maxRequestsPerMinute,
        max_tpm: this.config.maxTokensPerMinute
      },
      config: {
        model: 'gemini-1.5-flash',
        cache_ttl: this.config.defaultCacheTTL,
        max_prompt_length: this.config.maxPromptLength
      }
    }
  }

  private calculateCacheHitRatio(): number {
    // This would be calculated from metrics in a real implementation
    return 0.0 // Placeholder
  }

  // Cleanup methods
  private cleanupCache() {
    const now = Date.now()
    let cleaned = 0
    
    for (const [key, entry] of this.cache.entries()) {
      if (now - entry.timestamp > entry.ttl) {
        this.cache.delete(key)
        cleaned++
      }
    }
    
    if (cleaned > 0) {
      monitoring.info('AI cache cleanup completed', {
        cleaned_entries: cleaned,
        remaining_entries: this.cache.size
      })
    }
  }

  private cleanupRateLimits() {
    const now = Date.now()
    const windowDuration = 60 * 1000
    let cleaned = 0
    
    for (const [userId, limits] of this.rateLimits.entries()) {
      if (now - limits.windowStart > windowDuration * 2) {
        this.rateLimits.delete(userId)
        cleaned++
      }
    }
    
    if (cleaned > 0) {
      monitoring.info('AI rate limits cleanup completed', {
        cleaned_users: cleaned,
        active_users: this.rateLimits.size
      })
    }
  }
}

// Singleton instance
export const geminiAI = new GeminiAIService()

export default geminiAI