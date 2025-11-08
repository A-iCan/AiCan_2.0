// Subscription-first resource router
// Authority: Standard Operating Procedure v24.1

import { spawnSync } from "child_process";

// Expect a Python-based quota manager at aican/services/quota_manager.py or a service endpoint
export async function routeByResource(resource: string): Promise<boolean> {
  // In development/test, allow all requests if quota manager not configured
  if (process.env.QUOTA_FAIL_MODE === "open" || !process.env.QUOTA_MANAGER_PATH) {
    return true;
  }
  
  try {
    const python = process.env.PYTHON_CMD || "python3";
    const qm = process.env.QUOTA_MANAGER_PATH;
    const r = spawnSync(python, [qm, resource], { stdio: "ignore" });
    return r.status === 0;
  } catch {
    // Fail-open in dev; Continuous Integration must set fail-closed
    return process.env.QUOTA_FAIL_MODE !== "closed";
  }
}
