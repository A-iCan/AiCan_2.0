// ./ops/router.ts - CORRECTED IMPLEMENTATION

import { spawn } from "node:child_process";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { GoogleGenerativeAI } from "@google/generative-ai";
import Anthropic from "@anthropic-ai/sdk";
import * as yaml from "js-yaml";

type Task = "code_edit" | "summarize" | "extract_structured" | "plan" | "default";

interface ProviderConfig {
  type: string;
  models?: string[];
  api_key_env?: string;
  project_id_env?: string;
  location?: string;
  bin_env?: string;
}

interface RouteConfig {
  prefer: string[];
  fallback?: string[];
  model?: string;
  budget_usd?: number;
}

interface RouterConfig {
  providers: Record<string, ProviderConfig>;
  routes: Record<Task, RouteConfig>;
  billing: {
    monthly_hard_cap_usd: number;
    alerts: number[];
  };
  limits: Record<string, { rpm?: number; rps?: number }>;
}

interface UsageEntry {
  timestamp: string;
  provider: string;
  model: string;
  task: Task;
  tokens_in: number;
  tokens_out: number;
  cost_estimate_usd: number;
  latency_ms: number;
  agent: string;
}

class BudgetTracker {
  private spendFile: string;
  private monthlySpend: Map<string, number> = new Map();
  private monthlyCap: number;

  constructor(configPath: string) {
    this.spendFile = join(configPath, "../logs/monthly_spend.json");
    this.monthlyCap = 500; // Default, will be overridden
    this.loadSpend();
  }

  private loadSpend() {
    try {
      const data = JSON.parse(readFileSync(this.spendFile, "utf-8"));
      const now = new Date();
      const currentMonth = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
      
      if (data.month === currentMonth) {
        Object.entries(data.spend).forEach(([provider, amount]) => {
          this.monthlySpend.set(provider, amount as number);
        });
      } else {
        // New month, reset
        this.monthlySpend.clear();
      }
    } catch {
      // File doesn't exist, start fresh
      this.monthlySpend.clear();
    }
  }

  private saveSpend() {
    const now = new Date();
    const currentMonth = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
    const spendObj: Record<string, number> = {};
    this.monthlySpend.forEach((amount, provider) => {
      spendObj[provider] = amount;
    });
    
    const data = {
      month: currentMonth,
      spend: spendObj,
    };
    
    const fs = require("fs");
    const path = require("path");
    const dir = path.dirname(this.spendFile);
    if (!fs.existsSync(dir)) {
      fs.mkdirSync(dir, { recursive: true });
    }
    fs.writeFileSync(this.spendFile, JSON.stringify(data, null, 2));
  }

  checkBudget(provider: string, costEstimate: number, monthlyCap: number): boolean {
    this.monthlyCap = monthlyCap;
    const currentSpend = this.monthlySpend.get(provider) || 0;
    const totalSpend = Object.values(Object.fromEntries(this.monthlySpend)).reduce((a, b) => a + b, 0);
    
    // Check provider-specific budget
    if (currentSpend + costEstimate > monthlyCap * 0.5) {
      return false; // Provider exceeded 50% of monthly cap
    }
    
    // Check global monthly cap
    if (totalSpend + costEstimate > monthlyCap) {
      return false;
    }
    
    return true;
  }

  recordSpend(provider: string, cost: number) {
    const current = this.monthlySpend.get(provider) || 0;
    this.monthlySpend.set(provider, current + cost);
    this.saveSpend();
  }

  getSpend(provider?: string): number {
    if (provider) {
      return this.monthlySpend.get(provider) || 0;
    }
    return Array.from(this.monthlySpend.values()).reduce((a, b) => a + b, 0);
  }
}

class TelemetryLogger {
  private logFile: string;

  constructor(configPath: string) {
    const path = require("path");
    this.logFile = join(configPath, "../logs/usage.jsonl");
  }

  log(entry: UsageEntry) {
    const fs = require("fs");
    const path = require("path");
    const dir = path.dirname(this.logFile);
    if (!fs.existsSync(dir)) {
      fs.mkdirSync(dir, { recursive: true });
    }
    fs.appendFileSync(this.logFile, JSON.stringify(entry) + "\n");
  }
}

class ModelRouter {
  private config: RouterConfig;
  private budgetTracker: BudgetTracker;
  private telemetry: TelemetryLogger;

  constructor(configPath: string = "./ops/providers.yml") {
    const configContent = readFileSync(configPath, "utf-8");
    this.config = yaml.load(configContent) as RouterConfig;
    this.budgetTracker = new BudgetTracker(configPath);
    this.telemetry = new TelemetryLogger(configPath);
  }

  private estimateCost(provider: string, model: string, tokensIn: number, tokensOut: number): number {
    // Simplified cost estimation - replace with actual pricing tables
    const pricing: Record<string, Record<string, { input: number; output: number }>> = {
      anthropic_api: {
        "claude-3-7-sonnet-latest": { input: 0.000003, output: 0.000015 },
        "claude-opus-4-20250514": { input: 0.000015, output: 0.000075 },
      },
      vertex_gemini: {
        "gemini-2.0-pro": { input: 0.00000125, output: 0.000005 },
        "gemini-2.0-flash": { input: 0.000000075, output: 0.0000003 },
        "gemini-1.5-pro": { input: 0.00000125, output: 0.000005 },
      },
    };

    const modelPricing = pricing[provider]?.[model] || { input: 0, output: 0 };
    return tokensIn * modelPricing.input + tokensOut * modelPricing.output;
  }

  private pickRoute(task: Task): { provider: string; model?: string } {
    const route = this.config.routes[task] || this.config.routes.default;
    
    // Try preferred providers in order
    for (const providerName of route.prefer) {
      const provider = this.config.providers[providerName];
      if (!provider) continue;

      // Check if provider is available
      if (provider.api_key_env && !process.env[provider.api_key_env]) {
        continue; // Skip if API key not set
      }

      // Use specified model or first available model
      const model = route.model || provider.models?.[0];
      if (!model && provider.type !== "local_cli") {
        continue; // Need model for API providers
      }

      return { provider: providerName, model };
    }

    // Try fallback providers
    if (route.fallback) {
      for (const providerName of route.fallback) {
        const provider = this.config.providers[providerName];
        if (provider && process.env[provider.api_key_env || ""]) {
          const model = route.model || provider.models?.[0];
          return { provider: providerName, model };
        }
      }
    }

    throw new Error(`No available provider for task: ${task}`);
  }

  async runTask(
    task: Task,
    input: string,
    agent: string = "unknown",
    files?: Record<string, string>
  ): Promise<{ content: string; usage: UsageEntry }> {
    const startTime = Date.now();
    const route = this.pickRoute(task);
    const providerConfig = this.config.providers[route.provider];

    if (!providerConfig) {
      throw new Error(`Provider not found: ${route.provider}`);
    }

    // Estimate cost before request
    const tokensInEstimate = Math.ceil(input.length / 4); // Rough estimate
    const tokensOutEstimate = 1000; // Default estimate
    const costEstimate = this.estimateCost(
      route.provider,
      route.model || "",
      tokensInEstimate,
      tokensOutEstimate
    );

    // Check budget
    const routeConfig = this.config.routes[task] || this.config.routes.default;
    const budgetLimit = routeConfig.budget_usd || this.config.billing.monthly_hard_cap_usd;
    
    if (!this.budgetTracker.checkBudget(route.provider, costEstimate, this.config.billing.monthly_hard_cap_usd)) {
      throw new Error(
        `Budget exceeded for ${route.provider}. Current spend: $${this.budgetTracker.getSpend(route.provider).toFixed(2)}, Request: $${costEstimate.toFixed(4)}`
      );
    }

    let content: string;
    let actualTokensIn = tokensInEstimate;
    let actualTokensOut = tokensOutEstimate;

    try {
      if (providerConfig.type === "local_cli") {
        const bin = process.env[providerConfig.bin_env || ""];
        if (!bin) {
          throw new Error(`CLI binary not found: ${providerConfig.bin_env}`);
        }
        content = await this.runCli(bin, ["--stdin"], input);
      } else if (route.provider === "vertex_gemini") {
        const apiKey = process.env[providerConfig.api_key_env || ""];
        if (!apiKey) {
          throw new Error(`API key not found: ${providerConfig.api_key_env}`);
        }
        const genAI = new GoogleGenerativeAI(apiKey);
        const model = genAI.getGenerativeModel({ model: route.model || "gemini-2.0-pro" });
        const res = await model.generateContent(input);
        content = res.response.text();
        // Extract actual token counts from response if available
        if (res.response.usageMetadata) {
          actualTokensIn = res.response.usageMetadata.promptTokenCount || actualTokensIn;
          actualTokensOut = res.response.usageMetadata.candidatesTokenCount || actualTokensOut;
        }
      } else if (route.provider === "anthropic_api") {
        const apiKey = process.env[providerConfig.api_key_env || ""];
        if (!apiKey) {
          throw new Error(`API key not found: ${providerConfig.api_key_env}`);
        }
        const anthropic = new Anthropic({ apiKey });
        const res = await anthropic.messages.create({
          model: route.model || "claude-3-7-sonnet-latest",
          max_tokens: 2000,
          messages: [{ role: "user", content: input }],
        });
        content = res.content.map((c) => ("text" in c ? c.text : "")).join("\n");
        // Extract actual token counts
        if (res.usage) {
          actualTokensIn = res.usage.input_tokens;
          actualTokensOut = res.usage.output_tokens;
        }
      } else {
        throw new Error(`Unsupported provider: ${route.provider}`);
      }

      const latencyMs = Date.now() - startTime;
      const actualCost = this.estimateCost(route.provider, route.model || "", actualTokensIn, actualTokensOut);

      // Record spend
      this.budgetTracker.recordSpend(route.provider, actualCost);

      // Log telemetry
      const usageEntry: UsageEntry = {
        timestamp: new Date().toISOString(),
        provider: route.provider,
        model: route.model || "",
        task,
        tokens_in: actualTokensIn,
        tokens_out: actualTokensOut,
        cost_estimate_usd: actualCost,
        latency_ms: latencyMs,
        agent,
      };
      this.telemetry.log(usageEntry);

      return { content, usage: usageEntry };
    } catch (error) {
      // Fail fast - rethrow unexpected errors
      if (error instanceof Error) {
        throw error;
      }
      throw new Error(`Router error: ${String(error)}`);
    }
  }

  private runCli(bin: string, args: string[], stdin: string): Promise<string> {
    return new Promise((resolve, reject) => {
      const ps = spawn(bin, args);
      let out = "";
      let err = "";
      ps.stdout.on("data", (d) => (out += d.toString()));
      ps.stderr.on("data", (d) => (err += d.toString()));
      ps.on("close", (code) => {
        if (code === 0) {
          resolve(out);
        } else {
          reject(new Error(err || `CLI exited ${code}`));
        }
      });
      ps.stdin.write(stdin);
      ps.stdin.end();
    });
  }
}

// Export singleton instance
let routerInstance: ModelRouter | null = null;

export function getRouter(configPath?: string): ModelRouter {
  if (!routerInstance) {
    routerInstance = new ModelRouter(configPath);
  }
  return routerInstance;
}

export async function runTask(
  task: Task,
  input: string,
  agent: string = "unknown",
  files?: Record<string, string>
): Promise<{ content: string; usage: UsageEntry }> {
  return getRouter().runTask(task, input, agent, files);
}

export type { Task, UsageEntry };
