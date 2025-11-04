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

function handleError(error: any) {
  console.error(chalk.red("Error:"), error.message || error);
  process.exit(1);
}

export async function readFromSource(options: {
  file?: string;
  clipboard?: boolean;
  text?: string;
}): Promise<{ content: string; sourceDescription: string }> {
  if (options.file && (options.clipboard || options.text)) {
    throw new Error("Cannot specify more than one source (--file, --clipboard, or --text)");
  }

  if (options.file) {
    if (!fs.existsSync(options.file)) {
      throw new Error(`File ${options.file} does not exist`);
    }
    const content = fs.readFileSync(options.file, "utf-8");
    return { content, sourceDescription: `file: ${options.file}` };
  }

  if (options.clipboard) {
    const content = await clipboardy.read();
    return { content, sourceDescription: "clipboard" };
  }

  if (options.text) {
    return { content: options.text, sourceDescription: "provided text" };
  }

  // Default to reading from the last session
  const logger = new SessionLogger();
  const lastDir = logger.lastSessionDir();
  if (!lastDir) {
    throw new Error("No last session found. Use --file, --clipboard, or --text");
  }
  const transcriptPath = path.join(lastDir, "transcript.md");
  if (!fs.existsSync(transcriptPath)) {
    throw new Error("No transcript found in last session");
  }
  const content = fs.readFileSync(transcriptPath, "utf-8");
  return { content, sourceDescription: `last session: ${lastDir}` };
}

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
    try {
      const { content, sourceDescription } = await readFromSource(options);
      console.log(chalk.blue(`📖 Reading from ${sourceDescription}`));

      if (!content.trim()) {
        handleError("No content to save");
      }

      console.log(chalk.yellow("🔄 Saving to Notion..."));

      const title = options.title || (options.file ? path.basename(options.file) : `Content from ${sourceDescription}`);
      const tags = options.tags ? options.tags.split(",").map((t: string) => t.trim()) : undefined;
      const result = await saveTextToNotion({
        text: content,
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
        handleError(`Failed to save: ${result.error}`);
      }
    } catch (error) {
      handleError(error);
    }
  });

// Save to Clipboard Command
program
  .command("save-clipboard")
  .description("Save content to clipboard")
  .option("-f, --file <file>", "File to copy to clipboard")
  .option("-t, --text <text>", "Text to copy to clipboard")
  .action(async (options) => {
    try {
      const { content, sourceDescription } = await readFromSource(options);
      console.log(chalk.blue(`📖 Reading from ${sourceDescription}`));

      if (!content.trim()) {
        handleError("No content to save");
      }

      await clipboardy.write(content);
      console.log(chalk.green("✅ Copied to clipboard successfully"));
      console.log(chalk.gray(`📝 Length: ${content.length} characters`));
    } catch (error) {
      handleError(error);
    }
  });

// Parse and execute
if (process.env.JEST_WORKER_ID === undefined) {
  program.parse();
}