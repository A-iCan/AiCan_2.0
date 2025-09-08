const circuitBreaker = require('opossum');

class ResilientAIClient {
  constructor(options = {}) {
    this.options = {
      timeout: 30000,
      errorThresholdPercentage: 50,
      resetTimeout: 60000,
      retries: 3,
      ...options
    };

    this.breaker = circuitBreaker(this.makeRequest.bind(this), {
      timeout: this.options.timeout,
      errorThresholdPercentage: this.options.errorThresholdPercentage,
      resetTimeout: this.options.resetTimeout
    });
  }

  async makeRequest(url, data) {
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });

    if (!response.ok) {
      throw new Error(\`API request failed: \${response.status}\`);
    }

    return response.json();
  }

  async callWithRetry(url, data) {
    let attempt = 0;

    while (attempt <= this.options.retries) {
      try {
        return await this.breaker.fire(url, data);
      } catch (error) {
        if (attempt === this.options.retries) throw error;

        const delay = Math.pow(2, attempt) * 1000;
        await new Promise(resolve => setTimeout(resolve, delay));
        attempt++;
      }
    }
  }
}

module.exports = ResilientAIClient;
