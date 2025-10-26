// scripts/mint_agent_token_dev.js
// Usage: node scripts/mint_agent_token_dev.js --agent TestAgent1 --exp_seconds 300 --private_key_path ./dev_agent_key.pem
import fs from "fs";
import jwt from "jsonwebtoken";
import yargs from "yargs";

const argv = yargs(process.argv.slice(2))
  .option("agent", { type: "string", demandOption: true })
  .option("exp_seconds", { type: "number", default: 300 })
  .option("private_key_path", { type: "string", default: "./dev_agent_key.pem" })
  .argv;

const priv = fs.readFileSync(argv.private_key_path, "utf8");
const now = Math.floor(Date.now()/1000);
const payload = {
  iss: process.env.AGENT_TOKEN_ISSUER || "aican-agent",
  aud: process.env.AGENT_TOKEN_AUDIENCE || "bridge",
  sub: argv.agent,
  agent_id: argv.agent,
  iat: now,
  exp: now + argv.exp_seconds
};
const token = jwt.sign(payload, priv, { algorithm: "RS256" });
console.log(token);

