#!/usr/bin/env node

import "dotenv/config";
import { Command } from "commander";
import chalk from "chalk";
import clipboardy from "clipboardy";
import * as readline from "node:readline";
import fs from "node:fs";
import path from "node:path";
import { TerminalAgent } from "./agent.js";
import { SessionLogger, saveTextToNotion } from "./notionHub.js";
import { Tracer } from "./tracing/langfuse.js";

const program = new Command();

program
  .name("ts-llm-notion-agent")
  .description("TypeScript LLM Terminal Agent with Notion sync and Langfuse tracing")
  .version("0.1.0");

// REPL Command
program
  .command("repl")
  .description("Start interactive REPL with the terminal agent")
  .option("-m, --model <model>", "OpenAI model to use", process.env.OPENAI_MODEL || "gpt-4o-mini")
  .option("--no-confirm", "Skip confirmation prompts for destructive operations")
  .option("--goal <goal>", "Session goal/purpose")
  .option("--repo <repo>", "Repository context")
  .action(async (options) => {
    console.log(chalk.blue("🤖 TypeScript Terminal Agent REPL"));
    console.log(chalk.gray(`Model: ${options.model}`));
    console.log(chalk.gray("Type 'exit' to quit\n"));

    const agent = new TerminalAgent({ model: options.model, source: "REPL" });
    const rl = readline.createInterface({
      input: process.stdin,
      output: process.stdout,
      prompt: chalk.green(">>> ")
    });

    const runAgent = async (input: string) => {
      agent.user(input);
      console.log(chalk.yellow("\n🔄 Processing..."));
      
      try {
        const result = await agent.run({
          requireConfirm: options.confirm,
          goal: options.goal,
          repo: options.repo
        });
        
        if (result.traceId) {
          const traceUrl = Tracer.traceUrl(result.traceId);
          if (traceUrl) {
            console.log(chalk.gray(`\n📊 Trace: ${traceUrl}`));
          }
        }
      } catch (error) {
        console.error(chalk.red("Error:"), error);
      }
    };

    rl.prompt();
    rl.on("line", async (input) => {
      const trimmed = input.trim();
      if (trimmed === "exit" || trimmed === "quit") {
        rl.close();
        return;
      }
      if (trimmed) {
        await runAgent(trimmed);
      }
      rl.prompt();
    });

    rl.on("close", () => {
      console.log(chalk.blue("\n👋 Goodbye!"));
      process.exit(0);
    });
  });

// Chat Command
program
  .command("chat")
  .description("Single chat interaction with the terminal agent")
  .argument("<message>", "Message to send to the agent")
  .option("-m, --model <model>", "OpenAI model to use", process.env.OPENAI_MODEL || "gpt-4o-mini")
  .option("--no-confirm", "Skip confirmation prompts for destructive operations")
  .option("--goal <goal>", "Session goal/purpose")
  .option("--repo <repo>", "Repository context")
  .action(async (message, options) => {
    console.log(chalk.blue("🤖 TypeScript Terminal Agent"));
    console.log(chalk.gray(`Model: ${options.model}\n`));

    const agent = new TerminalAgent({ model: options.model, source: "Chat" });
    agent.user(message);

    try {
      const result = await agent.run({
        requireConfirm: options.confirm,
        goal: options.goal,
        repo: options.repo
      });

      if (result.traceId) {
        const traceUrl = Tracer.traceUrl(result.traceId);
        if (traceUrl) {
          console.log(chalk.gray(`\n📊 Trace: ${traceUrl}`));
        }
      }

      if (result.sessionDir) {
        console.log(chalk.gray(`📁 Session: ${result.sessionDir}`));
      }
    } catch (error) {
      console.error(chalk.red("Error:"), error);
      process.exit(1);
    }
  });

// Save to Notion Command
program
  .command("save-notion")
  .description("Save text from file or clipboard to Notion")
  .option("-f, --file <file>", "File to read and save to Notion")
  .option("-c, --clipboard", "Save clipboard content to Notion")
  .option("-t, --title <title>", "Custom title for the Notion page")
  .option("-s, --source <source>", "Source identifier", "CLI")
  .option("--repo <repo>", "Repository context")
  .option("--tags <tags>", "Comma-separated tags")
  .option("--model <model>", "Model used (for metadata)")
  .action(async (options) => {
    let text = "";
    let title = options.title;

    try {
      if (options.file && options.clipboard) {
        console.error(chalk.red("Error: Cannot specify both --file and --clipboard"));
        process.exit(1);
      }

      if (options.file) {
        if (!fs.existsSync(options.file)) {
          console.error(chalk.red(`Error: File ${options.file} does not exist`));
          process.exit(1);
        }
        text = fs.readFileSync(options.file, "utf-8");
        title = title || path.basename(options.file);
        console.log(chalk.blue(`📖 Reading from file: ${options.file}`));
      } else if (options.clipboard) {
        text = await clipboardy.read();
        title = title || "Clipboard content";
        console.log(chalk.blue("📋 Reading from clipboard"));
      } else {
        // Read from last session
        const logger = new SessionLogger();
        const lastDir = logger.lastSessionDir();
        if (!lastDir) {
          console.error(chalk.red("Error: No last session found. Use --file or --clipboard"));
          process.exit(1);
        }
        const transcriptPath = path.join(lastDir, "transcript.md");
        if (!fs.existsSync(transcriptPath)) {
          console.error(chalk.red("Error: No transcript found in last session"));
          process.exit(1);
        }
        text = fs.readFileSync(transcriptPath, "utf-8");
        title = title || "Last session";
        console.log(chalk.blue(`📖 Reading from last session: ${lastDir}`));
      }

      if (!text.trim()) {
        console.error(chalk.red("Error: No content to save"));
        process.exit(1);
      }

      console.log(chalk.yellow("🔄 Saving to Notion..."));

      const tags = options.tags ? options.tags.split(",").map((t: string) => t.trim()) : undefined;
      const result = await saveTextToNotion({
        text,
        source: options.source,
        title,
        repoRoot: options.repo,
        model: options.model,
        tags
      });

      if (result.ok) {
        console.log(chalk.green("✅ Saved to Notion successfully"));
        console.log(chalk.gray(`📄 Page ID: ${result.page_id}`));
        console.log(chalk.gray(`📝 Title: ${result.title}`));
      } else {
        console.error(chalk.red(`❌ Failed to save: ${result.error}`));
        process.exit(1);
      }
    } catch (error) {
      console.error(chalk.red("Error:"), error);
      process.exit(1);
    }
  });

// Save to Clipboard Command
program
  .command("save-clipboard")
  .description("Save content to clipboard")
  .option("-f, --file <file>", "File to copy to clipboard")
  .option("-t, --text <text>", "Text to copy to clipboard")
  .action(async (options) => {
    let text = "";

    try {
      if (options.file && options.text) {
        console.error(chalk.red("Error: Cannot specify both --file and --text"));
        process.exit(1);
      }

      if (options.file) {
        if (!fs.existsSync(options.file)) {
          console.error(chalk.red(`Error: File ${options.file} does not exist`));
          process.exit(1);
        }
        text = fs.readFileSync(options.file, "utf-8");
        console.log(chalk.blue(`📖 Reading from file: ${options.file}`));
      } else if (options.text) {
        text = options.text;
        console.log(chalk.blue("📝 Using provided text"));
      } else {
        // Read from last session
        const logger = new SessionLogger();
        const lastDir = logger.lastSessionDir();
        if (!lastDir) {
          console.error(chalk.red("Error: No last session found. Use --file or --text"));
          process.exit(1);
        }
        const transcriptPath = path.join(lastDir, "transcript.md");
        if (!fs.existsSync(transcriptPath)) {
          console.error(chalk.red("Error: No transcript found in last session"));
          process.exit(1);
        }
        text = fs.readFileSync(transcriptPath, "utf-8");
        console.log(chalk.blue(`📖 Reading from last session: ${lastDir}`));
      }

      if (!text.trim()) {
        console.error(chalk.red("Error: No content to save"));
        process.exit(1);
      }

      await clipboardy.write(text);
      console.log(chalk.green("✅ Copied to clipboard successfully"));
      console.log(chalk.gray(`📝 Length: ${text.length} characters`));
    } catch (error) {
      console.error(chalk.red("Error:"), error);
      process.exit(1);
    }
  });

// Optimizer Command
program
  .command("optimize-arrangement")
  .description("Run card arrangement optimizer")
  .option("-i, --iterations <iterations>", "Number of iterations per strategy", "100")
  .option("-o, --output <output>", "Output file path", "binh0-results-optimizer.json")
  .action(async (options) => {
    const { runOptimizer, randomStrategy, greedyStrategy, balancedStrategy } = await import("./ArrangementOptimizer.js");
    const iterations = parseInt(options.iterations, 10);

    console.log(chalk.blue("🃏 Running Arrangement Optimizer..."));
    console.log(chalk.gray(`Iterations: ${iterations}`));

    const randomResults = runOptimizer(randomStrategy, iterations);
    const greedyResults = runOptimizer(greedyStrategy, iterations);
    const balancedResults = runOptimizer(balancedStrategy, iterations);

    const output = {
      random: randomResults,
      greedy: greedyResults,
      balanced: balancedResults,
    };

    fs.writeFileSync(options.output, JSON.stringify(output, null, 2));
    console.log(chalk.green(`✅ Results saved to ${options.output}`));
  });

// Parse and execute
program.parse();