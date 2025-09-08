import * as functions from 'firebase-functions';
import * as admin from 'firebase-admin';
import * as express from 'express';
import * as cors from 'cors';

// Gemini AI Configuration
interface GeminiConfig {
  apiKey: string;
  defaultModel: string;
  fastModel: string;
  reasoningModel: string;
}

const getGeminiConfig = (): GeminiConfig => ({
  apiKey: process.env.GEMINI_API_KEY || functions.config().gemini?.api_key || '',
  defaultModel: 'gemini-1.5-flash', // Fast/cheap for routine processing
  fastModel: 'gemini-1.5-flash-8b', // Flash-Lite for very fast responses
  reasoningModel: 'gemini-1.5-pro' // Pro/2.x for complex arrival logic
});

// Initialize Firebase Admin SDK
admin.initializeApp();

const app = express();

// Middleware
app.use(cors({ origin: true }));
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Enhanced logging
app.use((req, res, next) => {
  console.log(`${new Date().toISOString()} ${req.method} ${req.path} - ${req.ip}`);
  next();
});

// Health endpoint with Gemini API status
app.get('/health', (req, res) => {
  const config = getGeminiConfig();

  res.json({
    ok: true,
    timestamp: new Date().toISOString(),
    service: 'aicanfly-firebase-functions',
    endpoints: ['/health', '/llm/idea', '/llm/spec', '/webhook/claude-coordination'],
    gemini_config: {
      api_configured: !!config.apiKey,
      default_model: config.defaultModel,
      fast_model: config.fastModel,
      reasoning_model: config.reasoningModel
    },
    deployment: {
      platform: 'firebase-functions',
      ready_for: 'vercel-production'
    }
  });
});

// Gemini API Integration
const callGeminiAPI = async (prompt: string, model: string, temperature: number = 0.7): Promise<any> => {
  const config = getGeminiConfig();

  if (!config.apiKey) {
    throw new Error('Gemini API key not configured');
  }

  // Simulate Gemini API call - replace with actual Google AI Studio/Vertex API
  // Using fetch to call Gemini API directly
  const apiUrl = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${config.apiKey}`;

  try {
    const response = await fetch(apiUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        contents: [{
          parts: [{ text: prompt }]
        }],
        generationConfig: {
          temperature: temperature,
          topK: 1,
          topP: 1,
          maxOutputTokens: 2048,
        }
      })
    });

    if (!response.ok) {
      console.warn(`Gemini API error ${response.status}, falling back to mock response`);
      // Fallback to mock response if API fails
      return {
        mock: true,
        response: `Mock AI response for: ${prompt}`,
        model: model
      };
    }

    const data = await response.json();
    return {
      mock: false,
      response: data.candidates?.[0]?.content?.parts?.[0]?.text || 'No response generated',
      model: model,
      usage: data.usageMetadata
    };
  } catch (error) {
    console.warn(`Gemini API call failed: ${error}, falling back to mock`);
    return {
      mock: true,
      response: `Mock AI response for: ${prompt}`,
      model: model
    };
  }
};

// LLM Idea endpoint - handles AI idea generation requests
app.post('/llm/idea', async (req, res) => {
  try {
    const { prompt, context, temperature = 0.7, complexity = 'routine' } = req.body;

    // Validate request
    if (!prompt) {
      return res.status(400).json({
        error: 'Missing required field: prompt',
        example: { prompt: "Generate app idea for travel booking", context: "mobile app", temperature: 0.7, complexity: "routine" }
      });
    }

    const config = getGeminiConfig();

    // Choose model based on complexity
    const selectedModel = complexity === 'complex' ? config.reasoningModel : config.fastModel;

    // Enhanced prompt for idea generation
    const enhancedPrompt = `Generate a creative and practical app idea based on: "${prompt}"

Context: ${context || 'general'}
Focus on: User needs, technical feasibility, and market potential
Format: Provide a concise title, description, and key features

Idea:`;

    // Store request in Firestore
    const firestore = admin.firestore();
    const eventDoc = await firestore.collection('webhook_events').add({
      event_type: 'llm_idea_request',
      prompt,
      context: context || 'general',
      temperature,
      complexity,
      model: selectedModel,
      timestamp: admin.firestore.FieldValue.serverTimestamp(),
      ip: req.ip
    });

    // Call Gemini API
    const geminiResult = await callGeminiAPI(enhancedPrompt, selectedModel, temperature);

    const response = {
      success: true,
      endpoint: 'idea',
      event_id: eventDoc.id,
      data: {
        idea: geminiResult.response,
        context: context || 'general',
        confidence: geminiResult.mock ? 0.5 : 0.9, // Lower confidence for mock responses
        generated_at: new Date().toISOString(),
        parameters: {
          temperature,
          model: selectedModel,
          complexity,
          mock: geminiResult.mock
        },
        usage: geminiResult.usage
      }
    };

    console.log(`💡 LLM Idea request processed: ${prompt} (${selectedModel})`);
    res.json(response);
  } catch (error) {
    console.error('Error in /llm/idea:', error);
    res.status(500).json({ error: 'Internal server error', details: (error as Error).message });
  }
});

// LLM Spec endpoint - handles AI specification generation with arrival-time logic
app.post('/llm/spec', async (req, res) => {
  try {
    const { idea, requirements, format = 'json', complexity = 'medium' } = req.body;

    // Validate request
    if (!idea) {
      return res.status(400).json({
        error: 'Missing required field: idea',
        example: { idea: "Flight booking app with arrival-time search", requirements: ["layover optimization", "price comparison"], format: "json", complexity: "complex" }
      });
    }

    const config = getGeminiConfig();

    // Use reasoning model for complex specs, especially arrival-time/layover logic
    const selectedModel = complexity === 'complex' || idea.toLowerCase().includes('arrival') ||
                          idea.toLowerCase().includes('layover') || idea.toLowerCase().includes('flight') ?
                          config.reasoningModel : config.defaultModel;

    // Enhanced prompt for specification generation
    const enhancedPrompt = `Create a detailed technical specification for: "${idea}"

Requirements: ${requirements ? requirements.join(', ') : 'Standard web application features'}

Please provide a comprehensive specification including:
1. Architecture overview
2. Core features and user stories
3. Technical stack recommendations
4. API endpoints and data models
5. Implementation timeline
6. Complexity assessment
7. Risk factors and mitigation strategies

${idea.toLowerCase().includes('arrival') || idea.toLowerCase().includes('flight') ?
`Special focus on:
- Arrival-time optimization algorithms
- Multi-leg flight combination logic
- Real-time pricing and availability
- Layover time calculations
- Virtual interlining capabilities` : ''}

Format as structured JSON with clear sections.

Specification:`;

    // Store request in Firestore
    const firestore = admin.firestore();
    const eventDoc = await firestore.collection('webhook_events').add({
      event_type: 'llm_spec_request',
      idea,
      requirements: requirements || [],
      format,
      complexity,
      model: selectedModel,
      timestamp: admin.firestore.FieldValue.serverTimestamp(),
      ip: req.ip
    });

    // Call Gemini API for specification generation
    const geminiResult = await callGeminiAPI(enhancedPrompt, selectedModel, 0.3); // Lower temperature for specs

    // Parse the specification or provide structured fallback
    let specification;
    try {
      // Try to parse as JSON if requested format is JSON
      if (format === 'json' && !geminiResult.mock) {
        specification = JSON.parse(geminiResult.response);
      } else {
        throw new Error('Use structured fallback');
      }
    } catch {
      // Structured fallback specification
      specification = {
        title: `Technical Specification: ${idea}`,
        requirements: requirements || [],
        architecture: idea.toLowerCase().includes('flight') ? 'microservices with real-time data' : 'standard web architecture',
        tech_stack: [
          'Next.js', 'TypeScript', 'Vercel',
          idea.toLowerCase().includes('flight') ? 'Flight APIs (Amadeus/Duffel)' : 'Standard APIs',
          'Firebase Functions', 'Firestore'
        ],
        core_features: requirements || ['User authentication', 'Data management', 'Responsive UI'],
        estimated_complexity: complexity,
        timeline: complexity === 'complex' ? '4-6 weeks' : '2-3 weeks',
        special_considerations: idea.toLowerCase().includes('arrival') ? [
          'Arrival-time optimization algorithms',
          'Multi-provider flight search integration',
          'Real-time price monitoring',
          'Layover calculation logic'
        ] : []
      };
    }

    const response = {
      success: true,
      endpoint: 'spec',
      event_id: eventDoc.id,
      data: {
        specification: specification,
        raw_response: geminiResult.mock ? undefined : geminiResult.response,
        format: format,
        generated_at: new Date().toISOString(),
        parameters: {
          model: selectedModel,
          complexity,
          mock: geminiResult.mock
        },
        usage: geminiResult.usage
      }
    };

    console.log(`📋 LLM Spec request processed: ${idea} (${selectedModel})`);
    res.json(response);
  } catch (error) {
    console.error('Error in /llm/spec:', error);
    res.status(500).json({ error: 'Internal server error', details: (error as Error).message });
  }
});

// Claude coordination webhook
app.post('/webhook/claude-coordination', async (req, res) => {
  try {
    const payload = req.body;

    // Store coordination event in Firestore
    const firestore = admin.firestore();
    const eventDoc = await firestore.collection('webhook_events').add({
      event_type: 'claude_coordination',
      payload,
      timestamp: admin.firestore.FieldValue.serverTimestamp(),
      ip: req.ip
    });

    console.log('🤖 Claude coordination webhook received:', payload);

    res.json({
      success: true,
      event_id: eventDoc.id,
      message: 'Claude coordination processed',
      timestamp: new Date().toISOString()
    });
  } catch (error) {
    console.error('Error in claude coordination webhook:', error);
    res.status(500).json({ error: 'Internal server error', details: (error as Error).message });
  }
});

// System health check function (scheduled)
export const systemHealthCheck = functions.pubsub.schedule('every 5 minutes').onRun(async (context) => {
  try {
    const firestore = admin.firestore();

    // Collect system metrics
    const healthData = {
      timestamp: admin.firestore.FieldValue.serverTimestamp(),
      status: 'online',
      functions_running: true,
      firestore_accessible: true,
      last_check: new Date().toISOString()
    };

    // Store health check
    await firestore.collection('system_health').add(healthData);

    console.log('✅ System health check completed');
    return null;
  } catch (error) {
    console.error('❌ System health check failed:', error);
    throw error;
  }
});

// Error handling
app.use((err: Error, req: express.Request, res: express.Response, next: express.NextFunction) => {
  console.error('Express error:', err);
  res.status(500).json({ error: 'Internal server error' });
});

// 404 handler
app.use((req: express.Request, res: express.Response) => {
  res.status(404).json({
    error: 'Endpoint not found',
    available_endpoints: ['/health', '/llm/idea', '/llm/spec', '/webhook/claude-coordination'],
    method: req.method,
    path: req.originalUrl
  });
});

// Export the Express app as a Firebase Function
export const api = functions.https.onRequest(app);
