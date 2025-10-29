import { ActionPanel, Action, Form, showToast, Toast, Detail } from "@raycast/api";
import { useState } from "react";
import { exec } from "child_process";
import { promisify } from "util";

const execAsync = promisify(exec);

export default function TestStoryGeneration() {
  const [prompt, setPrompt] = useState("A brave bunny goes trick-or-treating");
  const [result, setResult] = useState<string>("");

  async function generateStory() {
    showToast({
      style: Toast.Style.Animated,
      title: "Generating story...",
    });

    try {
      // Call the API directly
      const testScript = `
curl -X POST http://localhost:3003/api/generateStory \\
  -H "Content-Type: application/json" \\
  -d '{"prompt": "${prompt}", "storyLength": 3, "voice": "Kore"}' \\
  2>/dev/null
      `;

      const { stdout, stderr } = await execAsync(testScript);

      if (stderr) {
        throw new Error(stderr);
      }

      // Parse response
      const data = JSON.parse(stdout);
      
      // Check what we got
      const report = `
# Story Generation Test Results

## ✅ API Response

**Title:** ${data.title || "N/A"}

**Pages:** ${data.pages?.length || 0}

---

## First Page Analysis

${data.pages?.[0] ? `
**Text:** ${data.pages[0].text?.slice(0, 100)}...

**Has imageUrl:** ${!!data.pages[0].imageUrl ? "✅ YES" : "❌ NO"}
**imageUrl prefix:** ${data.pages[0].imageUrl?.slice(0, 40) || "N/A"}

**Has audioData:** ${!!data.pages[0].audioData ? "✅ YES" : "❌ NO"}
**audioData value:** ${data.pages[0].audioData?.slice(0, 40) || "N/A"}

${data.pages[0].audioData === "...base64_data..." ? 
  "⚠️ **WARNING:** Audio is placeholder string!" : ""}
` : "No pages generated"}

---

## Diagnostic Findings

${!data.pages?.[0]?.imageUrl ? "❌ **PROBLEM:** No imageUrl in API response" : ""}
${data.pages?.[0]?.audioData === "...base64_data..." ? "❌ **PROBLEM:** audioData is placeholder, not real base64" : ""}
${data.pages?.[0]?.imageUrl && data.pages?.[0]?.audioData !== "...base64_data..." ? "✅ API response looks good" : ""}

---

## Next Steps

1. Copy the diagnostic script from "Run Full Diagnostic"
2. Open http://localhost:3003 in browser
3. Run diagnostic in browser console
4. Compare API response (here) with store state (browser)
      `;

      setResult(report);

      showToast({
        style: Toast.Style.Success,
        title: "Story generated",
      });
    } catch (error: any) {
      showToast({
        style: Toast.Style.Failure,
        title: "Generation failed",
        message: error.message,
      });
      setResult(`# Error\n\n\`\`\`\n${error.message}\n\`\`\``);
    }
  }

  if (!result) {
    return (
      <Form
        actions={
          <ActionPanel>
            <Action.SubmitForm
              title="Generate Story"
              onSubmit={generateStory}
            />
          </ActionPanel>
        }
      >
        <Form.TextField
          id="prompt"
          title="Story Prompt"
          placeholder="A brave bunny goes trick-or-treating"
          value={prompt}
          onChange={setPrompt}
        />
        <Form.Description text="This will call the API and show you exactly what's returned" />
      </Form>
    );
  }

  return (
    <Detail
      markdown={result}
      actions={
        <ActionPanel>
          <Action
            title="Test Again"
            onAction={() => setResult("")}
          />
          <Action.CopyToClipboard
            title="Copy Results"
            content={result}
          />
        </ActionPanel>
      }
    />
  );
}

