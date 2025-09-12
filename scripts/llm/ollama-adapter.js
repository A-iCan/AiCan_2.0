/**
 * AiCan S2 Ollama Adapter - Local LLM Integration
 * Research-validated multi-model routing with cost optimization
 * Based on: Ollama API specification and Google IDX multi-model patterns
 */

const http = require('http');
const { performance } = require('perf_hooks');

class OllamaAdapter {
    constructor(options = {}) {
        this.baseUrl = options.baseUrl || 'http://127.0.0.1:11434';
        this.defaultModel = options.model || process.env.OLLAMA_MODEL || 'llama3';
        this.timeout = options.timeout || 30000;
    }

    async generate(prompt, options = {}) {
        const startTime = performance.now();
        
        const payload = JSON.stringify({
            model: options.model || this.defaultModel,
            prompt,
            stream: false,
            options: {
                temperature: options.temperature || 0.7,
                top_p: options.topP || 0.9
            }
        });

        const requestOptions = {
            hostname: '127.0.0.1',
            port: 11434,
            path: '/api/generate',
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Content-Length': Buffer.byteLength(payload)
            },
            timeout: this.timeout
        };

        try {
            const response = await this._makeRequest(requestOptions, payload);
            const endTime = performance.now();
            
            return {
                text: response.response || '',
                model: response.model,
                latency: Math.round(endTime - startTime),
                tokens: response.eval_count || 0,
                cost: 0, // Local model = no cost
                provider: 'ollama-local'
            };
        } catch (error) {
            throw new Error(`Ollama request failed: ${error.message}`);
        }
    }

    _makeRequest(options, payload) {
        return new Promise((resolve, reject) => {
            const req = http.request(options, (res) => {
                let chunks = [];
                res.on('data', chunk => chunks.push(chunk));
                res.on('end', () => {
                    try {
                        const body = JSON.parse(Buffer.concat(chunks).toString('utf8'));
                        if (res.statusCode >= 200 && res.statusCode < 300) {
                            resolve(body);
                        } else {
                            reject(new Error(`HTTP ${res.statusCode}: ${body.error || 'Unknown error'}`));
                        }
                    } catch (parseError) {
                        reject(new Error(`Response parsing failed: ${parseError.message}`));
                    }
                });
            });

            req.on('error', reject);
            req.on('timeout', () => {
                req.destroy();
                reject(new Error('Request timeout'));
            });

            req.write(payload);
            req.end();
        });
    }

    async healthCheck() {
        try {
            const response = await this.generate('Hello', { model: this.defaultModel });
            return {
                status: 'healthy',
                model: this.defaultModel,
                latency: response.latency
            };
        } catch (error) {
            return {
                status: 'unhealthy',
                error: error.message
            };
        }
    }
}

// CLI interface
if (require.main === module) {
    const args = process.argv.slice(2);
    const command = args[0];
    
    if (command === 'health') {
        const adapter = new OllamaAdapter();
        adapter.healthCheck().then(result => {
            console.log(JSON.stringify(result, null, 2));
            process.exit(result.status === 'healthy' ? 0 : 1);
        });
    } else {
        const prompt = args.join(' ') || 'Hello from AiCan S2 Local LLM integration.';
        const adapter = new OllamaAdapter();
        
        adapter.generate(prompt).then(result => {
            console.log(result.text);
            console.error(`[DEBUG] Model: ${result.model}, Latency: ${result.latency}ms, Tokens: ${result.tokens}`);
        }).catch(error => {
            console.error(`Error: ${error.message}`);
            process.exit(1);
        });
    }
}

module.exports = { OllamaAdapter };
