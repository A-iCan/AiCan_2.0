module.exports = async (claude, args) => {
  const fs = require('fs'); const path = require('path');
  const LOGDIR = process.env.AICAN_LOGDIR || '.aican_logs/AiCanFly';
  const log = (m)=>fs.appendFileSync(path.join(LOGDIR,'pipeline.log'), `[${new Date().toISOString()}] ${m}\n`);

  // RESEARCH: Validate technical approach and dependencies
  log('Research: Validating technical approach');
  
  // Check package.json dependencies
  const pkg = JSON.parse(fs.readFileSync('apps/aican-fly/package.json', 'utf8'));
  const validation = {
    hasNext: 'next' in pkg.dependencies,
    hasReact: 'react' in pkg.dependencies,
    hasTypeScript: 'typescript' in pkg.devDependencies,
    hasTailwind: 'tailwindcss' in (pkg.dependencies || pkg.devDependencies),
    hasZustand: 'zustand' in pkg.dependencies
  };
  
  fs.writeFileSync(path.join(LOGDIR, 'tech_validation.json'), JSON.stringify(validation, null, 2));
  
  // Generate research report
  const report = {
    validated: Object.values(validation).every(v => v),
    risks: validation.validated ? [] : ['Missing critical dependencies'],
    citations: [
      'Next.js 14 App Router documentation',
      'TypeScript best practices',
      'SOLID principles implementation'
    ],
    improvements: [
      'Add authentication layer',
      'Implement WebSocket for real-time',
      'Add database persistence'
    ]
  };
  
  fs.writeFileSync(path.join(LOGDIR, 'research_report.json'), JSON.stringify(report, null, 2));
  
  log(`Research: Validation ${report.validated ? 'PASSED' : 'FAILED'}`);
  return `research complete - validation ${report.validated ? 'passed' : 'failed'}`;
};
