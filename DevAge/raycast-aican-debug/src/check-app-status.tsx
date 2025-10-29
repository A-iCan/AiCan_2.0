import { ActionPanel, Action, List, Icon, Color } from "@raycast/api";
import { useEffect, useState } from "react";
import { exec } from "child_process";
import { promisify } from "util";

const execAsync = promisify(exec);

interface StatusCheck {
  name: string;
  status: "success" | "warning" | "error" | "loading";
  message: string;
  action?: string;
}

export default function CheckAppStatus() {
  const [checks, setChecks] = useState<StatusCheck[]>([
    { name: "Dev Server", status: "loading", message: "Checking..." },
    { name: "Git Status", status: "loading", message: "Checking..." },
    { name: "Dependencies", status: "loading", message: "Checking..." },
    { name: "Build", status: "loading", message: "Checking..." },
  ]);

  useEffect(() => {
    runChecks();
  }, []);

  async function runChecks() {
    const results: StatusCheck[] = [];

    // Check 1: Dev server
    try {
      await execAsync("lsof -ti:3003");
      results.push({
        name: "Dev Server",
        status: "success",
        message: "Running on port 3003",
        action: "open http://localhost:3003",
      });
    } catch {
      results.push({
        name: "Dev Server",
        status: "error",
        message: "Not running",
        action: "cd /Users/nguythe/DevAge/projects/AiCan_Read && npm run dev",
      });
    }

    // Check 2: Git status
    try {
      const { stdout } = await execAsync(
        "cd /Users/nguythe/DevAge/projects/AiCan_Read && git status --porcelain"
      );
      if (stdout.trim()) {
        results.push({
          name: "Git Status",
          status: "warning",
          message: `${stdout.split("\n").length} uncommitted changes`,
          action: "cd /Users/nguythe/DevAge/projects/AiCan_Read && git status",
        });
      } else {
        results.push({
          name: "Git Status",
          status: "success",
          message: "Clean working directory",
        });
      }
    } catch (error) {
      results.push({
        name: "Git Status",
        status: "error",
        message: "Could not check git status",
      });
    }

    // Check 3: Dependencies
    try {
      await execAsync("cd /Users/nguythe/DevAge/projects/AiCan_Read && npm list --depth=0");
      results.push({
        name: "Dependencies",
        status: "success",
        message: "All dependencies installed",
      });
    } catch {
      results.push({
        name: "Dependencies",
        status: "error",
        message: "Missing dependencies",
        action: "cd /Users/nguythe/DevAge/projects/AiCan_Read && npm install",
      });
    }

    // Check 4: Last build
    try {
      const { stdout } = await execAsync(
        "ls -la /Users/nguythe/DevAge/projects/AiCan_Read/dist 2>/dev/null | head -2"
      );
      if (stdout.includes("index.html")) {
        results.push({
          name: "Build",
          status: "success",
          message: "Production build exists",
        });
      } else {
        results.push({
          name: "Build",
          status: "warning",
          message: "No production build",
          action: "cd /Users/nguythe/DevAge/projects/AiCan_Read && npm run build",
        });
      }
    } catch {
      results.push({
        name: "Build",
        status: "warning",
        message: "No dist directory",
      });
    }

    setChecks(results);
  }

  function getIcon(status: StatusCheck["status"]) {
    switch (status) {
      case "success":
        return { source: Icon.CheckCircle, tintColor: Color.Green };
      case "warning":
        return { source: Icon.ExclamationMark, tintColor: Color.Yellow };
      case "error":
        return { source: Icon.XMarkCircle, tintColor: Color.Red };
      case "loading":
        return { source: Icon.CircleProgress, tintColor: Color.Blue };
    }
  }

  return (
    <List isLoading={checks.some((c) => c.status === "loading")}>
      <List.Section title="AiCan Read Status">
        {checks.map((check) => (
          <List.Item
            key={check.name}
            icon={getIcon(check.status)}
            title={check.name}
            subtitle={check.message}
            accessories={[
              {
                text: check.status.toUpperCase(),
                icon: getIcon(check.status),
              },
            ]}
            actions={
              check.action && (
                <ActionPanel>
                  <Action.CopyToClipboard
                    title="Copy Fix Command"
                    content={check.action}
                  />
                  <Action.Paste
                    title="Paste Fix Command"
                    content={check.action}
                  />
                </ActionPanel>
              )
            }
          />
        ))}
      </List.Section>
      <List.Section title="Quick Actions">
        <List.Item
          icon={Icon.Terminal}
          title="Refresh Status"
          actions={
            <ActionPanel>
              <Action title="Refresh" onAction={runChecks} />
            </ActionPanel>
          }
        />
      </List.Section>
    </List>
  );
}

