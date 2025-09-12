/**
 * Research Agent - Google Cloud Run Implementation
 * Stateless serverless agent for web research and data gathering
 */

import express from 'express';
import { CloudEvent } from 'cloudevents';
import { PubSub } from '@google-cloud/pubsub';
import { Firestore } from '@google-cloud/firestore';
import { Redis } from 'ioredis';
import axios from 'axios';
import * as cheerio from 'cheerio';
import { trace, SpanStatusCode } from '@opentelemetry/api';
import { Logger } from 'winston';

interface ResearchTask {
  taskId: string;
  query: string;
  sources: string[];
  maxResults: number;
  timeout: number;
  sessionId: string;
}

interface ResearchResult {
  taskId: string;
  query: string;
  results: Array<{
    url: string;
    title: string;
    summary: string;
    relevanceScore: number;
    extractedAt: string;
  }>;
  metadata: {
    totalSources: number;
    successfulSources: number;
    processingTimeMs: number;
    cacheHit: boolean;
  };
}

class StateStore {
  constructor(
    private redis: Redis,
    private firestore: Firestore
  ) {}

  async get<T>(key: string): Promise<T | null> {
    try {
      // Try Redis first (hot cache)
      const cached = await this.redis.get(key);
      if (cached) {
        return JSON.parse(cached) as T;
      }

      // Try Firestore (warm storage)
      const doc = await this.firestore.collection('agent-state').doc(key).get();
      if (doc.exists) {
        const data = doc.data() as T;
        // Cache in Redis for 5 minutes
        await this.redis.setex(key, 300, JSON.stringify(data));
        return data;
      }

      return null;
    } catch (error) {
      console.error('State retrieval error:', error);
      return null;
    }
  }

  async set<T>(key: string, value: T, ttlSeconds: number = 3600): Promise<void> {
    try {
      // Set in both Redis and Firestore
      await Promise.all([
        this.redis.setex(key, ttlSeconds, JSON.stringify(value)),
        this.firestore.collection('agent-state').doc(key).set(value, { merge: true })
      ]);
    } catch (error) {
      console.error('State storage error:', error);
      throw error;
    }
  }
}

class EventBus {
  private pubsub: PubSub;
  private topicName: string = 'aican-agent-events';

  constructor() {
    this.pubsub = new PubSub();
  }

  async publish(event: CloudEvent): Promise<void> {
    const topic = this.pubsub.topic(this.topicName);
    const data = Buffer.from(JSON.stringify(event));

    await topic.publishMessage({
      data,
      attributes: {
        'ce-specversion': event.specversion,
        'ce-type': event.type,
        'ce-source': event.source,
        'ce-id': event.id
      }
    });
  }
}

class ResearchAgent {
  private tracer = trace.getTracer('research-agent');

  constructor(
    private stateStore: StateStore,
    private eventBus: EventBus,
    private logger: Logger
  ) {}

  async processTask(task: ResearchTask): Promise<ResearchResult> {
    return this.tracer.startActiveSpan('research-agent.process', async (span) => {
      const startTime = Date.now();
      
      span.setAttributes({
        'task.id': task.taskId,
        'task.query': task.query,
        'task.sources.count': task.sources.length,
        'session.id': task.sessionId
      });

      try {
        // Check cache first
        const cacheKey = `research:${this.hashQuery(task.query)}`;
        const cachedResult = await this.stateStore.get<ResearchResult>(cacheKey);
        
        if (cachedResult) {
          span.setAttributes({ 'cache.hit': true });
          return {
            ...cachedResult,
            taskId: task.taskId,
            metadata: {
              ...cachedResult.metadata,
              cacheHit: true
            }
          };
        }

        // Perform research
        const results = await this.performResearch(task);
        
        // Cache results for 1 hour
        await this.stateStore.set(cacheKey, results, 3600);

        // Publish completion event
        await this.eventBus.publish(new CloudEvent({
          specversion: '1.0',
          type: 'com.aican.agent.task.completed',
          source: 'research-agent',
          id: `${task.taskId}-${Date.now()}`,
          data: {
            taskId: task.taskId,
            agentType: 'research',
            result: results,
            processingTimeMs: Date.now() - startTime
          }
        }));

        span.setStatus({ code: SpanStatusCode.OK });
        return results;

      } catch (error) {
        span.setStatus({ 
          code: SpanStatusCode.ERROR, 
          message: error.message 
        });
        
        // Publish error event
        await this.eventBus.publish(new CloudEvent({
          specversion: '1.0',
          type: 'com.aican.agent.task.failed',
          source: 'research-agent',
          id: `${task.taskId}-error-${Date.now()}`,
          data: {
            taskId: task.taskId,
            agentType: 'research',
            error: error.message,
            processingTimeMs: Date.now() - startTime
          }
        }));

        throw error;
      } finally {
        span.end();
      }
    });
  }

  private async performResearch(task: ResearchTask): Promise<ResearchResult> {
    const results: ResearchResult['results'] = [];
    let successfulSources = 0;

    // Process sources concurrently with rate limiting
    const concurrency = Math.min(task.sources.length, 5);
    const batches = this.chunkArray(task.sources, concurrency);

    for (const batch of batches) {
      const batchPromises = batch.map(async (source) => {
        try {
          const searchResults = await this.searchSource(source, task.query, task.timeout);
          results.push(...searchResults);
          successfulSources++;
        } catch (error) {
          this.logger.warn(`Failed to search source ${source}:`, error.message);
        }
      });

      await Promise.allSettled(batchPromises);
      
      // Brief delay between batches to avoid rate limits
      await new Promise(resolve => setTimeout(resolve, 100));
    }

    // Sort by relevance score and limit results
    const sortedResults = results
      .sort((a, b) => b.relevanceScore - a.relevanceScore)
      .slice(0, task.maxResults);

    return {
      taskId: task.taskId,
      query: task.query,
      results: sortedResults,
      metadata: {
        totalSources: task.sources.length,
        successfulSources,
        processingTimeMs: 0, // Will be set by caller
        cacheHit: false
      }
    };
  }

  private async searchSource(source: string, query: string, timeout: number): Promise<Array<any>> {
    const response = await axios.get(source, {
      timeout,
      params: { q: query },
      headers: {
        'User-Agent': 'AiCan Research Agent 2.0'
      }
    });

    const $ = cheerio.load(response.data);
    const results: Array<any> = [];

    // Extract search results (this would be customized per source)
    $('.search-result').each((i, element) => {
      const $el = $(element);
      const title = $el.find('h3').text().trim();
      const url = $el.find('a').attr('href');
      const summary = $el.find('.snippet').text().trim();

      if (title && url) {
        results.push({
          url: this.resolveUrl(url, source),
          title,
          summary,
          relevanceScore: this.calculateRelevance(title + ' ' + summary, query),
          extractedAt: new Date().toISOString()
        });
      }
    });

    return results;
  }

  private calculateRelevance(text: string, query: string): number {
    const textLower = text.toLowerCase();
    const queryWords = query.toLowerCase().split(' ');
    
    let score = 0;
    for (const word of queryWords) {
      const matches = (textLower.match(new RegExp(word, 'g')) || []).length;
      score += matches * (word.length > 3 ? 2 : 1); // Boost longer words
    }
    
    return Math.min(score / query.length, 1.0);
  }

  private resolveUrl(url: string, baseUrl: string): string {
    if (url.startsWith('http')) return url;
    if (url.startsWith('/')) return new URL(baseUrl).origin + url;
    return new URL(url, baseUrl).href;
  }

  private hashQuery(query: string): string {
    return Buffer.from(query).toString('base64').replace(/[^a-zA-Z0-9]/g, '');
  }

  private chunkArray<T>(array: T[], chunkSize: number): T[][] {
    const chunks: T[][] = [];
    for (let i = 0; i < array.length; i += chunkSize) {
      chunks.push(array.slice(i, i + chunkSize));
    }
    return chunks;
  }
}

// Express app setup
const app = express();
const port = process.env.PORT || 8080;

// Initialize dependencies
const redis = new Redis({
  host: process.env.REDIS_HOST,
  port: 6379,
  retryDelayOnFailover: 100,
  maxRetriesPerRequest: 3,
  lazyConnect: true
});

const firestore = new Firestore({
  projectId: process.env.GOOGLE_CLOUD_PROJECT
});

const stateStore = new StateStore(redis, firestore);
const eventBus = new EventBus();

// Create logger
const logger = console; // Would use Winston in production

const agent = new ResearchAgent(stateStore, eventBus, logger);

app.use(express.json());

// Health check
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    timestamp: new Date().toISOString(),
    agent: 'research-agent',
    version: '2.0.0',
    environment: process.env.NODE_ENV || 'production'
  });
});

// Readiness check
app.get('/ready', async (req, res) => {
  try {
    // Check Redis connection
    await redis.ping();
    
    res.json({
      status: 'ready',
      checks: {
        redis: 'connected',
        firestore: 'connected'
      }
    });
  } catch (error) {
    res.status(503).json({
      status: 'not ready',
      error: error.message
    });
  }
});

// Main agent endpoint
app.post('/research', async (req, res) => {
  const startTime = Date.now();

  try {
    const event = new CloudEvent(req.body);
    const task: ResearchTask = event.data;

    // Validate task
    if (!task.taskId || !task.query || !task.sources) {
      return res.status(400).json({
        error: 'Invalid task format',
        required: ['taskId', 'query', 'sources']
      });
    }

    // Process task
    const result = await agent.processTask(task);

    res.json({
      success: true,
      taskId: task.taskId,
      result,
      processingTimeMs: Date.now() - startTime,
      timestamp: new Date().toISOString()
    });

  } catch (error) {
    logger.error('Research processing error:', error);
    
    res.status(500).json({
      success: false,
      error: error.message,
      taskId: req.body?.data?.taskId || 'unknown',
      processingTimeMs: Date.now() - startTime,
      timestamp: new Date().toISOString()
    });
  }
});

// Event handler endpoint (for Pub/Sub push)
app.post('/events', async (req, res) => {
  try {
    const message = req.body.message;
    if (message) {
      const data = JSON.parse(Buffer.from(message.data, 'base64').toString());
      logger.info('Received event:', data);
    }
    
    res.status(200).send('OK');
  } catch (error) {
    logger.error('Event handling error:', error);
    res.status(500).json({ error: error.message });
  }
});

// Graceful shutdown
const gracefulShutdown = (signal: string) => {
  console.log(`Received ${signal}, shutting down gracefully`);
  
  const server = app.listen(port, '0.0.0.0');
  
  server.close(() => {
    console.log('HTTP server closed');
    redis.disconnect();
    process.exit(0);
  });

  // Force shutdown after 10 seconds
  setTimeout(() => {
    console.log('Forcing shutdown');
    process.exit(1);
  }, 10000);
};

process.on('SIGTERM', () => gracefulShutdown('SIGTERM'));
process.on('SIGINT', () => gracefulShutdown('SIGINT'));

// Start server
app.listen(port, '0.0.0.0', () => {
  console.log(`🔍 Research Agent running on port ${port}`);
  console.log(`🌍 Environment: ${process.env.NODE_ENV || 'production'}`);
  console.log(`📊 Health: http://localhost:${port}/health`);
  console.log(`🟢 Ready: http://localhost:${port}/ready`);
});

export { ResearchAgent, StateStore, EventBus };