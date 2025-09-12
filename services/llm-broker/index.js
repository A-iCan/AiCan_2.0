#!/usr/bin/env node
import fs from "fs";
const [,,APP,PROMPT]=process.argv;
if(!APP||!PROMPT){ console.error("usage: llm-broker <App> <Prompt>"); process.exit(64); }
const low = PROMPT.toLowerCase();
let language="node", framework="express";
if(low.includes("python")) { language="python"; framework="fastapi"; }
else if(low.includes("go")){ language="go"; framework="gin"; }
const components=[{name:"api",purpose:"Handle requests"}];
if(low.includes("database")) components.push({name:"db",purpose:"Persistence"});
const bp = {
  appName: APP,
  version: "v7.0",
  description: `Generated from prompt: ${PROMPT.slice(0,120)}…`,
  parameters: { language, framework },
  components
};
console.log(JSON.stringify(bp,null,2));
