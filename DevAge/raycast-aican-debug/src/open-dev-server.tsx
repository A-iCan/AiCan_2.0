import { showToast, Toast, open, closeMainWindow } from "@raycast/api";
import { exec } from "child_process";
import { promisify } from "util";

const execAsync = promisify(exec);

export default async function OpenDevServer() {
  await closeMainWindow();
  
  showToast({
    style: Toast.Style.Animated,
    title: "Checking dev server...",
  });

  try {
    // Check if server is already running
    try {
      await execAsync("lsof -ti:3003");
      // Server is running, just open browser
      await open("http://localhost:3003");
      showToast({
        style: Toast.Style.Success,
        title: "Opened in browser",
        message: "Dev server already running",
      });
    } catch {
      // Server not running, start it
      showToast({
        style: Toast.Style.Animated,
        title: "Starting dev server...",
      });

      // Start dev server in background
      exec(
        "cd /Users/nguythe/DevAge/projects/AiCan_Read && npm run dev",
        (error) => {
          if (error) {
            showToast({
              style: Toast.Style.Failure,
              title: "Failed to start server",
              message: error.message,
            });
          }
        }
      );

      // Wait a bit for server to start
      await new Promise((resolve) => setTimeout(resolve, 3000));

      // Open browser
      await open("http://localhost:3003");

      showToast({
        style: Toast.Style.Success,
        title: "Dev server started",
        message: "Opening in browser...",
      });
    }
  } catch (error: any) {
    showToast({
      style: Toast.Style.Failure,
      title: "Error",
      message: error.message,
    });
  }
}

