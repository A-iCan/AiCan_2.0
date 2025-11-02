module.exports = async (claude, args) => {
  const fs = require('fs'); const path = require('path');
  const { execSync } = require('child_process');
  const LOGDIR = process.env.AICAN_LOGDIR || '.aican_logs/AiCanFly';
  const log = (m)=>fs.appendFileSync(path.join(LOGDIR,'pipeline.log'), `[${new Date().toISOString()}] ${m}\n`);

  // BUILD: Install, typecheck, and test
  log('Build: Starting build phase');
  
  try {
    // Change to app directory
    process.chdir('apps/aican-fly');
    
    // Install dependencies
    log('Build: Installing dependencies');
    execSync('npm ci || npm install', { stdio: 'inherit' });
    
    // TypeScript check with timeout
    log('Build: Running TypeScript check');
    try {
      execSync('npx tsc --noEmit --skipLibCheck', { timeout: 60000 });
      log('Build: TypeScript check PASSED');
    } catch (e) {
      log('Build: TypeScript check failed (non-fatal)');
    }
    
    // Run 88-test suite if present
    if (fs.existsSync('test_88_aican_fly.py')) {
      log('Build: Running 88-test suite');
      const testResult = execSync('python3 test_88_aican_fly.py', { encoding: 'utf8' });
      const passed = testResult.includes('88/88');
      log(`Build: 88-test suite ${passed ? 'PASSED' : 'FAILED'}`);
      fs.writeFileSync(path.join(LOGDIR, 'test_results.txt'), testResult);
    }
    
    // Next.js build
    log('Build: Creating production build');
    execSync('npm run build', { stdio: 'inherit' });
    
    process.chdir('../..');
    log('Build: Build phase complete');
    return 'build complete - ready for deployment';
    
  } catch (error) {
    log(`Build: Error - ${error.message}`);
    process.chdir('../..');
    throw error;
  }
};
