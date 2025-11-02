module.exports = async (claude, args) => {
  const fs = require('fs'); const path = require('path');
  const { execSync } = require('child_process');
  const LOGDIR = process.env.AICAN_LOGDIR || '.aican_logs/AiCanFly';
  const log = (m)=>fs.appendFileSync(path.join(LOGDIR,'pipeline.log'), `[${new Date().toISOString()}] ${m}\n`);

  // DEPLOY: Production deployment to Vercel
  log('Deploy: Starting deployment');
  
  try {
    process.chdir('apps/aican-fly');
    
    const author = process.env.VERCEL_GIT_COMMIT_AUTHOR_NAME || 'AiCan Bot';
    const email = process.env.VERCEL_GIT_COMMIT_AUTHOR_EMAIL || 'bot@aican.fly';
    
    // Vercel deployment with URL capture
    log('Deploy: Deploying to Vercel');
    const deployCmd = `VERCEL_GIT_COMMIT_AUTHOR_NAME="${author}" ` +
                     `VERCEL_GIT_COMMIT_AUTHOR_EMAIL="${email}" ` +
                     'npx vercel --prod --yes 2>&1';
    
    const deployOutput = execSync(deployCmd, { encoding: 'utf8' });
    fs.writeFileSync(path.join(LOGDIR, 'vercel.out'), deployOutput);
    
    // Extract deployment URL
    const urlMatch = deployOutput.match(/https:\/\/[^\s]+\.vercel\.app/);
    if (urlMatch) {
      const deployUrl = urlMatch[0];
      log(`Deploy: Success - ${deployUrl}`);
      fs.writeFileSync(path.join(LOGDIR, 'deploy_url.txt'), deployUrl);
      
      // Update project status
      const status = {
        deployed: true,
        url: deployUrl,
        timestamp: new Date().toISOString()
      };
      fs.writeFileSync(path.join(LOGDIR, 'deploy_status.json'), JSON.stringify(status, null, 2));
    } else {
      log('Deploy: Completed but URL not captured');
    }
    
    process.chdir('../..');
    return 'deploy complete - application live';
    
  } catch (error) {
    log(`Deploy: Error - ${error.message}`);
    process.chdir('../..');
    throw error;
  }
};
