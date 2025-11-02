module.exports = {
  apps: [
    { 
      name: 'aicanfly-collab', 
      script: 'node', 
      args: 'scripts/collab-agent.js', 
      env: { SYNERGY_TOPIC: 'synergy:fleet:AiCanFly' } 
    }
  ]
}