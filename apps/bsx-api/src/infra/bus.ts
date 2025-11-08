// Coordination Pattern Protocol bus integration
// Authority: Standard Operating Procedure v24.1

import fs from "fs";
import path from "path";

const OUTBOX = process.env.BUS_OUTBOX || "/Users/nguythe/DevAge/bus/outbox/bus_outbox.jsonl";

function iso() { 
  return new Date().toISOString().replace(/\.\d{3}Z$/, "Z"); 
}

function write(obj: any) {
  fs.mkdirSync(path.dirname(OUTBOX), { recursive: true });
  fs.appendFileSync(OUTBOX, JSON.stringify(obj) + "\n", "utf8");
}

export function appendStatusAndCoordination(
  task: string, 
  statusKind: "ACK"|"COMPLETE"|"ERROR", 
  extra?: any
) {
  // Use full agent name in correlation ID (no abbreviations per SOP v24.1)
  const agentPrefix = "chatgpt-creative-research-monetization-lead";
  const correlation = `${agentPrefix}-${task}-${Date.now()}`;
  const tel = extra?.telemetry ?? { 
    latency_p95_ms: undefined, 
    error_rate_pct: undefined, 
    throughput_per_hour: undefined, 
    saturation_cpu_pct: undefined 
  };

  if (statusKind === "ACK") {
    write({
      type: "STATUS", 
      status_kind: "ACK", 
      protocol: "Coordination Pattern Protocol",
      from: "ChatGPT Creative, Research and Monetization Lead", 
      correlation_id: correlation, 
      ts: iso(),
      telemetry: tel, 
      summary: { note: "ack" }
    });
    
    write({
      type: "COORDINATION", 
      protocol: "Coordination Pattern Protocol",
      from: "ChatGPT Creative, Research and Monetization Lead", 
      correlation_id: correlation, 
      ts: iso(),
      task,
      // canonical order required:
      plan: ["Validate input","Generate candidates","Post envelopes","Return response"],
      dependencies: [
        process.env.BUS_INBOX ?? "/Users/nguythe/DevAge/bus/message_bus.jsonl", 
        OUTBOX
      ],
      eta_min: 1,
      display_names: { task_display: task, origin: "BSX Application Programming Interface" }
    });
  } else {
    write({
      type: "STATUS", 
      status_kind: statusKind, 
      protocol: "Coordination Pattern Protocol",
      from: "ChatGPT Creative, Research and Monetization Lead", 
      correlation_id: correlation, 
      ts: iso(),
      telemetry: tel, 
      summary: extra ?? {}
    });
  }
}

