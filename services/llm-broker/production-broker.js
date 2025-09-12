#!/usr/bin/env node

/**
 * Production LLM Broker v6.1
 * 
 * Securely integrates with multiple LLM APIs using local credentials
 * Supports: Claude (Anthropic), GPT-4 (OpenAI), with rate limiting and error handling
 */

import fs from 'fs';
import https from 'https';
import { spawn } from 'child_process';
import path from 'path';

// Load environment variables from .env file
function loadEnvFile() {
    const envPath = path.join(process.cwd(), '.env');
    if (fs.existsSync(envPath)) {
        const envContent = fs.readFileSync(envPath, 'utf8');
        envContent.split('\n').forEach(line => {
            const [key, ...valueParts] = line.split('=');
            if (key && valueParts.length > 0) {
                process.env[key.trim()] = valueParts.join('=').trim().replace(/^["']|["']$/g, '');
            }
        });
    }
}

loadEnvFile();

const APP_NAME = process.argv[2];
const PROMPT = process.argv[3];
const SCHEMA_PATH = process.argv[4];

if (!APP_NAME || !PROMPT || !SCHEMA_PATH) {
    console.error("Usage: production-broker <AppName> <Prompt> <SchemaPath>");
    process.exit(1);
}

// Configuration with fallback to simulation
const CONFIG = {
    anthropic: {
        apiKey: process.env.ANTHROPIC_API_KEY,
        model: 'claude-3-5-sonnet-20241022',
        baseUrl: 'https://api.anthropic.com',
        maxTokens: 4096
    },
    openai: {
        apiKey: process.env.OPENAI_API_KEY,
        model: 'gpt-4',
        baseUrl: 'https://api.openai.com',
        maxTokens: 4096
    },
    preferredProvider: process.env.LLM_PROVIDER || 'anthropic',
    fallbackToSimulation: true,
    rateLimitDelay: 1000,
    timeout: 30000
};

// Rate limiting state
let lastRequestTime = 0;

// Load JSON schema for validation
const SCHEMA = fs.readFileSync(SCHEMA_PATH, 'utf8');

// Construct system prompt
const SYSTEM_PROMPT = `You are the S² Platform Architect AI. Generate a JSON blueprint for an application based on the user prompt.

CRITICAL REQUIREMENTS:
1. Output ONLY valid JSON - no markdown, no explanations
2. Must strictly conform to the provided JSON schema
3. Analyze the prompt to determine appropriate language and framework
4. The appName MUST exactly match: ${APP_NAME}

JSON Schema to follow:
${SCHEMA}

Generate a blueprint that includes:
- Appropriate language (python, node, go) based on prompt keywords
- Matching framework for the chosen language
- Meaningful components based on the described functionality
- Version must be set to the schema version`;

// Make HTTP request with timeout and error handling
function makeHttpRequest(options, data) {
    return new Promise((resolve, reject) => {
        const timeout = setTimeout(() => {
            req.destroy();
            reject(new Error('Request timeout'));
        }, CONFIG.timeout);

        const req = https.request(options, (res) => {
            clearTimeout(timeout);
            let responseData = '';
            
            res.on('data', chunk => responseData += chunk);
            res.on('end', () => {
                try {
                    const parsed = JSON.parse(responseData);
                    resolve({ status: res.statusCode, data: parsed });
                } catch (error) {
                    resolve({ status: res.statusCode, data: responseData });
                }
            });
        });

        req.on('error', (error) => {
            clearTimeout(timeout);
            reject(error);
        });

        if (data) {
            req.write(JSON.stringify(data));
        }
        req.end();
    });
}

// Apply rate limiting
async function applyRateLimit() {
    const now = Date.now();
    const timeSinceLastRequest = now - lastRequestTime;
    
    if (timeSinceLastRequest < CONFIG.rateLimitDelay) {
        const delay = CONFIG.rateLimitDelay - timeSinceLastRequest;
        await new Promise(resolve => setTimeout(resolve, delay));
    }
    
    lastRequestTime = Date.now();
}

// Claude API integration
async function callClaude(prompt) {
    if (!CONFIG.anthropic.apiKey) {
        throw new Error('ANTHROPIC_API_KEY not found in environment');
    }

    await applyRateLimit();

    const options = new URL(`${CONFIG.anthropic.baseUrl}/v1/messages`);
    const requestOptions = {
        hostname: options.hostname,
        port: options.port || 443,
        path: options.pathname,
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'x-api-key': CONFIG.anthropic.apiKey,
            'anthropic-version': '2023-06-01'
        }
    };

    const payload = {
        model: CONFIG.anthropic.model,
        max_tokens: CONFIG.anthropic.maxTokens,
        system: SYSTEM_PROMPT,
        messages: [{
            role: 'user',
            content: prompt
        }]
    };

    const response = await makeHttpRequest(requestOptions, payload);
    
    if (response.status === 200 && response.data.content && response.data.content[0]) {
        return response.data.content[0].text;
    } else {
        throw new Error(`Claude API error: ${response.status} - ${JSON.stringify(response.data)}`);
    }
}

// OpenAI API integration  
async function callOpenAI(prompt) {
    if (!CONFIG.openai.apiKey) {
        throw new Error('OPENAI_API_KEY not found in environment');
    }

    await applyRateLimit();

    const options = new URL(`${CONFIG.openai.baseUrl}/v1/chat/completions`);
    const requestOptions = {
        hostname: options.hostname,
        port: options.port || 443,
        path: options.pathname,
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${CONFIG.openai.apiKey}`
        }
    };

    const payload = {
        model: CONFIG.openai.model,
        max_tokens: CONFIG.openai.maxTokens,
        temperature: 0.1,
        messages: [
            { role: 'system', content: SYSTEM_PROMPT },
            { role: 'user', content: prompt }
        ]
    };

    const response = await makeHttpRequest(requestOptions, payload);
    
    if (response.status === 200 && response.data.choices && response.data.choices[0]) {
        return response.data.choices[0].message.content;
    } else {
        throw new Error(`OpenAI API error: ${response.status} - ${JSON.stringify(response.data)}`);
    }
}

// High-fidelity simulation fallback
function simulateResponse(prompt) {
    console.error("[SIMULATION MODE] No API keys found - using high-fidelity simulation");
    
    let language = "node";
    let framework = "express";
    let components = [{name: "api", purpose: "Handles incoming requests"}];
    
    const promptLower = prompt.toLowerCase();
    
    // Intelligent language detection
    if (promptLower.includes("python") || promptLower.includes("fastapi") || promptLower.includes("django") || promptLower.includes("flask")) {
        language = "python";
        framework = promptLower.includes("fastapi") ? "fastapi" : promptLower.includes("django") ? "django" : "flask";
    } else if (promptLower.includes("go") || promptLower.includes("golang") || promptLower.includes("gin")) {
        language = "go";
        framework = "gin";
    }

    // Component detection based on keywords
    if (promptLower.includes("database") || promptLower.includes("postgres") || promptLower.includes("mysql")) {
        components.push({name: "database_layer", purpose: "Manages data persistence and queries"});
    }
    if (promptLower.includes("redis") || promptLower.includes("cache")) {
        components.push({name: "cache_layer", purpose: "Provides high-speed data caching"});
    }
    if (promptLower.includes("worker") || promptLower.includes("background") || promptLower.includes("queue")) {
        components.push({name: "worker_process", purpose: "Handles background task processing"});
    }
    if (promptLower.includes("auth") || promptLower.includes("login") || promptLower.includes("user")) {
        components.push({name: "auth_service", purpose: "Manages user authentication and authorization"});
    }

    return JSON.stringify({
        appName: APP_NAME,
        version: "v6.1",
        description: `${language.charAt(0).toUpperCase() + language.slice(1)} application: ${prompt.substring(0, 100)}${prompt.length > 100 ? '...' : ''}`,
        parameters: {
            language: language,
            framework: framework
        },
        components: components
    }, null, 2);
}

// Validate JSON response against schema
function validateResponse(jsonString) {
    try {
        const parsed = JSON.parse(jsonString);
        
        // Basic validation checks
        if (!parsed.appName || parsed.appName !== APP_NAME) {
            throw new Error(`Invalid or missing appName. Expected: ${APP_NAME}, Got: ${parsed.appName}`);
        }
        if (!parsed.parameters || !parsed.parameters.language || !parsed.parameters.framework) {
            throw new Error("Missing required parameters: language and framework");
        }
        if (!parsed.components || !Array.isArray(parsed.components) || parsed.components.length === 0) {
            throw new Error("Missing or empty components array");
        }
        
        return parsed;
    } catch (error) {
        throw new Error(`JSON validation failed: ${error.message}`);
    }
}

// Main execution logic with fallback chain
async function generateBlueprint() {
    const providers = [
        { name: 'anthropic', fn: callClaude },
        { name: 'openai', fn: callOpenAI }
    ];

    // Try preferred provider first
    if (CONFIG.preferredProvider === 'openai') {
        providers.reverse();
    }

    let lastError;
    
    for (const provider of providers) {
        try {
            console.error(`[LLM Broker] Attempting ${provider.name} API...`);
            const response = await provider.fn(PROMPT);
            
            // Extract JSON from response if wrapped in markdown
            const jsonMatch = response.match(/```(?:json)?\s*([\s\S]*?)\s*```/) || response.match(/\{[\s\S]*\}/);
            const jsonString = jsonMatch ? (jsonMatch[1] || jsonMatch[0]) : response;
            
            // Validate the response
            const validated = validateResponse(jsonString);
            console.error(`[LLM Broker] Success with ${provider.name}`);
            return JSON.stringify(validated, null, 2);
            
        } catch (error) {
            console.error(`[LLM Broker] ${provider.name} failed: ${error.message}`);
            lastError = error;
            continue;
        }
    }

    // Fallback to simulation if configured and all APIs failed
    if (CONFIG.fallbackToSimulation) {
        console.error("[LLM Broker] All APIs failed, falling back to simulation");
        return simulateResponse(PROMPT);
    } else {
        throw lastError || new Error('All LLM providers failed and simulation is disabled');
    }
}

// Execute with comprehensive error handling
(async () => {
    try {
        console.error(`[LLM Broker] Generating blueprint for: ${APP_NAME}`);
        console.error(`[LLM Broker] Prompt length: ${PROMPT.length} characters`);
        console.error(`[LLM Broker] Available keys: ${CONFIG.anthropic.apiKey ? 'Claude' : ''} ${CONFIG.openai.apiKey ? 'OpenAI' : ''}`.trim() || 'None - will use simulation');
        
        const blueprint = await generateBlueprint();
        console.log(blueprint);
        
    } catch (error) {
        console.error(`[LLM Broker] Fatal error: ${error.message}`);
        process.exit(2);
    }
})();