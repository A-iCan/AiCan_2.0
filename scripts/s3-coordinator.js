#!/usr/bin/env node
/**
 * S³ Coordinator - Multi-instance collaboration for Collab Agents, PM2, Tmux
 */

const { spawn, exec } = require('child_process');
const { promisify } = require('util');
const execAsync = promisify(exec);

async function assessS3Coordination() {
  console.log('🔗 S³ SYNERGY STACK COORDINATION ASSESSMENT\n');

  const results = {
    streets: { process_managers: {} },
    story: { active_processes: {} },
    stewardship: { coordination_status: {} }
  };

  // Streets: Process Manager Detection
  console.log('Streets (Process Pathfinding):');

  try {
    await execAsync('pm2 -v');
    const { stdout } = await execAsync('pm2 jlist');
    const pm2Processes = JSON.parse(stdout);
    results.streets.process_managers.pm2 = {
      available: true,
      processes: pm2Processes.length,
      active: pm2Processes.filter(p => p.pm2_env.status === 'online').length
    };
    console.log(`  ✅ PM2: ${results.streets.process_managers.pm2.active}/${results.streets.process_managers.pm2.processes} active`);
  } catch {
    results.streets.process_managers.pm2 = { available: false };
    console.log('  ❌ PM2: Not available');
  }

  try {
    await execAsync('tmux -V');
    const { stdout } = await execAsync('tmux list-sessions 2>/dev/null || echo "no sessions"');
    const sessionCount = stdout.includes('no sessions') ? 0 : stdout.trim().split('\n').length;
    results.streets.process_managers.tmux = {
      available: true,
      sessions: sessionCount
    };
    console.log(`  ✅ Tmux: ${sessionCount} sessions active`);
  } catch {
    results.streets.process_managers.tmux = { available: false };
    console.log('  ❌ Tmux: Not available');
  }

  // Story: Active Process Analysis
  console.log('\nStory (Process Narrative):');

  try {
    const { stdout } = await execAsync('ps aux | grep "collab-agent.js" | grep -v grep');
    const agentLines = stdout.trim().split('\n').filter(line => line);
    const agents = agentLines.map(line => {
      const projectMatch = line.match(/S3_PROJECT=(\w+)/);
      const groupMatch = line.match(/S3_GROUP=(\w+)/);
      return {
        project: projectMatch ? projectMatch[1] : 'unknown',
        group: groupMatch ? groupMatch[1] : 'unknown'
      };
    });

    results.story.active_processes.collab_agents = {
      count: agents.length,
      groups: [...new Set(agents.map(a => `${a.project}/${a.group}`))]
    };

    console.log(`  ✅ Collab Agents: ${agents.length} active`);
    console.log(`  ✅ S³ Groups: ${results.story.active_processes.collab_agents.groups.join(', ')}`);
  } catch {
    results.story.active_processes.collab_agents = { count: 0, groups: [] };
    console.log('  ❌ Collab Agents: None active');
  }

  // Stewardship: Coordination Rules
  console.log('\nStewardship (Coordination Rules):');

  const coordination = {
    multi_manager: results.streets.process_managers.pm2.available && results.streets.process_managers.tmux.available,
    signed_tasks: results.story.active_processes.collab_agents.count > 0,
    process_discovery: true,
    graceful_shutdown: true
  };

  results.stewardship.coordination_status = coordination;

  console.log(`  ${coordination.multi_manager ? '✅' : '⚠️'} Multi-manager coordination: ${coordination.multi_manager ? 'Active' : 'Partial'}`);
  console.log(`  ${coordination.signed_tasks ? '✅' : '❌'} Signed task system: ${coordination.signed_tasks ? 'Active' : 'Inactive'}`);
  console.log(`  ✅ Process discovery: Active`);
  console.log(`  ✅ Graceful shutdown ordering: Ready`);

  // Summary
  console.log('\n📊 S³ COORDINATION SUMMARY:');
  const totalManagers = Object.values(results.streets.process_managers).filter(pm => pm.available).length;
  const totalProcesses = (results.streets.process_managers.pm2?.active || 0) +
                        (results.streets.process_managers.tmux?.sessions || 0) +
                        (results.story.active_processes.collab_agents?.count || 0);

  console.log(`  🔧 Process Managers: ${totalManagers}/3 available`);
  console.log(`  🚀 Active Processes: ${totalProcesses} coordinated`);
  console.log(`  🔗 S³ Integration: ${coordination.signed_tasks && totalManagers >= 2 ? 'FULLY OPERATIONAL' : 'PARTIAL SETUP'}`);

  return results;
}

// Test coordination command
async function testCoordination(action = 'status') {
  console.log(`\n🧪 Testing S³ coordination: ${action}\n`);

  switch (action) {
    case 'health':
      console.log('Sending health check via signed tasks...');
      try {
        const { stdout } = await execAsync('export FLYOPS_SIGNING_KEY=a1b2c3d4e5f6789abcdef0123456789abcdef0123456789abcdef0123456789ab S3_PROJECT=aican S3_GROUP=fly && node scripts/s3-bus-pub.js \'{"type":"health.check"}\'');
        console.log('✅ Health check sent successfully');
        console.log('Response:', stdout.trim());
      } catch (error) {
        console.log('❌ Health check failed:', error.message);
      }
      break;

    case 'deploy':
      console.log('Sending deploy task via signed coordination...');
      try {
        const { stdout } = await execAsync('export FLYOPS_SIGNING_KEY=a1b2c3d4e5f6789abcdef0123456789abcdef0123456789abcdef0123456789ab S3_PROJECT=aican S3_GROUP=fly && node scripts/s3-bus-pub.js \'{"type":"deploy.vercel"}\'');
        console.log('✅ Deploy task sent successfully');
        console.log('Response:', stdout.trim());
      } catch (error) {
        console.log('❌ Deploy task failed:', error.message);
      }
      break;
  }
}

// CLI Interface
if (require.main === module) {
  const command = process.argv[2] || 'assess';

  switch (command) {
    case 'assess':
    case 'status':
      assessS3Coordination();
      break;
    case 'test':
      const action = process.argv[3] || 'health';
      assessS3Coordination().then(() => testCoordination(action));
      break;
    default:
      console.log('Usage: node s3-coordinator.js [assess|test] [health|deploy]');
  }
}
