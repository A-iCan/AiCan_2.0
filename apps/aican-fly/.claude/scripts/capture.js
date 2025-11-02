module.exports = async (claude, args) => {
  const fs = require('fs'); const path = require('path');
  const LOGDIR = process.env.AICAN_LOGDIR || '.aican_logs/AiCanFly';
  fs.mkdirSync(LOGDIR, { recursive: true });
  const log = (m)=>fs.appendFileSync(path.join(LOGDIR,'pipeline.log'), `[${new Date().toISOString()}] ${m}\n`);

  // CAPTURE: Gather requirements and initialize project structure
  log('Capture: Starting requirements gathering');
  
  // Create project spec file
  const spec = {
    name: process.env.CLAUDE_PROJECT_NAME || 'AiCanFly',
    created: new Date().toISOString(),
    phases: ['capture', 'enrich', 'research', 'build', 'deploy'],
    status: 'capture_in_progress'
  };
  
  fs.writeFileSync(path.join(LOGDIR, 'project_spec.json'), JSON.stringify(spec, null, 2));
  
  // Initialize data directory for project state
  fs.mkdirSync('data', { recursive: true });
  
  log('Capture: Requirements gathered, project spec created');
  return 'capture complete - requirements documented';
};
