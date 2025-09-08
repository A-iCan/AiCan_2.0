import fs from 'fs';

/**
 * Simplified Notion Enhanced Integration (no external dependencies)
 * Processes enhanced AI Studio responses with ops and notion blocks
 */
class NotionEnhancedIntegrationSimple {
  constructor() {
    this.builtAppsDbId = process.env.NOTION_BUILT_APPS_DB_ID || 'demo-built-apps';
    this.changelogDbId = process.env.NOTION_CHANGELOG_DB_ID || 'demo-changelog';
  }

  /**
   * Process enhanced AI Studio response with ops and notion blocks
   */
  async processEnhancedResponse(aiResponse) {
    console.log('🚀 Processing Enhanced AI Studio Response...\n');

    const results = {
      router: await this.processRouterOps(aiResponse.ops?.router),
      tests: await this.processTestResults(aiResponse.ops?.tests),
      notionActions: await this.executeNotionActions(aiResponse.notion?.actions || [], aiResponse),
      mermaid: await this.processMermaidDiagram(aiResponse.notion?.mermaid),
      summary: await this.generateProcessingSummary(aiResponse)
    };

    console.log('\n✅ Enhanced Integration Complete\n');
    return results;
  }

  /**
   * Process router operations and log fallback usage
   */
  async processRouterOps(routerOps) {
    if (!routerOps) {
      console.log('⚠️  No router ops data provided');
      return null;
    }

    console.log('🔀 Router Operations:');
    console.log(`   Route Used: ${routerOps.usedRoute}`);
    console.log(`   Fallback Used: ${routerOps.fallbackUsed ? 'Yes' : 'No'}`);
    if (routerOps.stdoutNote) {
      console.log(`   Note: ${routerOps.stdoutNote}`);
    }

    const routerLog = {
      timestamp: new Date().toISOString(),
      usedRoute: routerOps.usedRoute,
      fallbackUsed: routerOps.fallbackUsed,
      stdoutNote: routerOps.stdoutNote
    };

    // Log to artifacts
    const logPath = 'artifacts/router_ops_log.json';
    const existingLogs = fs.existsSync(logPath) ?
      JSON.parse(fs.readFileSync(logPath, 'utf8')) : [];

    existingLogs.push(routerLog);
    fs.writeFileSync(logPath, JSON.stringify(existingLogs, null, 2));

    return routerLog;
  }

  /**
   * Process test results and update compliance tracking
   */
  async processTestResults(testOps) {
    if (!testOps) {
      console.log('⚠️  No test ops data provided');
      return null;
    }

    const complianceStatus = {
      timestamp: testOps.timestamp,
      suite: testOps.suite,
      passed: testOps.passed,
      total: testOps.total,
      passRate: ((testOps.passed / testOps.total) * 100).toFixed(1) + '%',
      compliant: testOps.passed === testOps.total
    };

    console.log('🧪 Test Results:');
    console.log(`   Suite: ${testOps.suite}`);
    console.log(`   Results: ${testOps.passed}/${testOps.total} (${complianceStatus.passRate})`);
    console.log(`   Status: ${complianceStatus.compliant ? '✅ Compliant' : '❌ Non-Compliant'}`);

    // Update compliance report
    const compliancePath = 'artifacts/compliance_tracking.json';
    const existingCompliance = fs.existsSync(compliancePath) ?
      JSON.parse(fs.readFileSync(compliancePath, 'utf8')) : { history: [] };

    existingCompliance.latest = complianceStatus;
    existingCompliance.history.push(complianceStatus);
    fs.writeFileSync(compliancePath, JSON.stringify(existingCompliance, null, 2));

    return complianceStatus;
  }

  /**
   * Execute Notion actions based on AI response
   */
  async executeNotionActions(actions, fullResponse) {
    if (!actions || !Array.isArray(actions) || actions.length === 0) {
      console.log('⚠️  No Notion actions specified');
      return [];
    }

    console.log('📝 Notion Actions:');
    const results = [];

    for (const action of actions) {
      console.log(`   Executing: ${action}`);
      try {
        let result;
        switch (action) {
          case 'createChangelogEntry':
            result = await this.createChangelogEntry(fullResponse);
            break;
          case 'normalizeQueue':
            result = await this.normalizeFlightQueue(fullResponse.flights);
            break;
          case 'linkSourceApp':
            result = await this.linkToBuiltAppsDb(fullResponse);
            break;
          case 'enrichBuildTask':
            result = await this.enrichBuildTask(fullResponse);
            break;
          case 'appendAcceptanceCriteria':
            result = await this.appendAcceptanceCriteria(fullResponse);
            break;
          case 'standupSummary':
            result = await this.createStandupSummary(fullResponse);
            break;
          default:
            result = { success: false, error: `Unknown action: ${action}` };
        }

        console.log(`   Result: ${result.success ? '✅ Success' : '❌ Failed'}`);
        results.push({ action, result });
      } catch (error) {
        console.log(`   Result: ❌ Error - ${error.message}`);
        results.push({ action, result: { success: false, error: error.message } });
      }
    }

    return results;
  }

  /**
   * Process Mermaid diagram and validate syntax
   */
  async processMermaidDiagram(mermaidOps) {
    if (!mermaidOps) {
      console.log('⚠️  No Mermaid diagram provided');
      return null;
    }

    console.log('🎨 Mermaid Diagram Processing:');

    try {
      const diagram = mermaidOps.diagram;

      // Validate diagram syntax (basic checks)
      const validations = {
        startsWithFlowchart: diagram.startsWith('flowchart TD'),
        hasRawNewlines: this.checkForRawNewlines(diagram),
        hasValidStructure: diagram.includes('subgraph') || diagram.includes('-->'),
        embedUrlProvided: !!mermaidOps.embedUrl
      };

      console.log(`   Starts with 'flowchart TD': ${validations.startsWithFlowchart ? '✅' : '❌'}`);
      console.log(`   No raw newlines in labels: ${!validations.hasRawNewlines ? '✅' : '❌'}`);
      console.log(`   Has valid structure: ${validations.hasValidStructure ? '✅' : '❌'}`);
      console.log(`   Embed URL provided: ${validations.embedUrlProvided ? '✅' : '❌'}`);

      let lintStatus = 'ok';
      let lintMessage = 'Diagram syntax validated';

      if (!validations.startsWithFlowchart) {
        lintStatus = 'error';
        lintMessage = 'Diagram must start with "flowchart TD"';
      } else if (validations.hasRawNewlines) {
        lintStatus = 'error';
        lintMessage = 'Raw newlines detected in node labels. Use <br/> instead.';
      }

      // Generate embed URL if not provided and diagram is valid
      let embedUrl = mermaidOps.embedUrl;
      if (!embedUrl && lintStatus === 'ok') {
        const encoded = Buffer.from(diagram).toString('base64');
        embedUrl = `https://mermaid.ink/svg/${encoded}`;
        console.log(`   Generated embed URL: ${embedUrl.substring(0, 50)}...`);
      }

      const result = {
        diagram,
        embedUrl,
        lint: {
          status: lintStatus,
          message: lintMessage
        },
        validations
      };

      // Save diagram for reference
      const diagramPath = 'artifacts/mermaid_diagram.md';
      fs.writeFileSync(diagramPath, `\`\`\`mermaid\n${diagram}\n\`\`\``);
      console.log(`   Diagram saved to: ${diagramPath}`);

      return result;
    } catch (error) {
      console.log(`   Error: ${error.message}`);
      return {
        ...mermaidOps,
        lint: {
          status: 'error',
          message: error.message
        }
      };
    }
  }

  /**
   * Check for raw newlines in Mermaid node labels
   */
  checkForRawNewlines(diagram) {
    const nodePattern = /\[[^\]]*\]/g;
    const nodes = diagram.match(nodePattern) || [];
    return nodes.some(node => node.includes('\n'));
  }

  /**
   * Create changelog entry (simulated)
   */
  async createChangelogEntry(response) {
    const entry = {
      timestamp: new Date().toISOString(),
      title: `Flight Search Update - ${new Date().toLocaleDateString()}`,
      flights: response.flights?.length || 0,
      router: response.ops?.router?.usedRoute,
      tests: `${response.ops?.tests?.passed}/${response.ops?.tests?.total}`
    };

    const changelogPath = 'artifacts/changelog_entries.json';
    const existing = fs.existsSync(changelogPath) ?
      JSON.parse(fs.readFileSync(changelogPath, 'utf8')) : [];

    existing.push(entry);
    fs.writeFileSync(changelogPath, JSON.stringify(existing, null, 2));

    return {
      success: true,
      entry,
      path: changelogPath
    };
  }

  /**
   * Normalize flight search queue
   */
  async normalizeFlightQueue(flights) {
    if (!flights || !Array.isArray(flights)) {
      return { success: false, error: 'No flights data provided' };
    }

    const normalized = flights.map((flight, index) => ({
      id: index + 1,
      origin: flight.origin,
      destination: flight.destination,
      departureTime: flight.departureTime,
      arrivalTime: flight.arrivalTime,
      price: flight.price,
      airline: flight.airline,
      type: flight.type,
      meetsWindows: flight.meetsWindows,
      mctOk: flight.mctOk,
      fareKind: flight.fareKind
    }));

    const queuePath = 'artifacts/normalized_flight_queue.json';
    fs.writeFileSync(queuePath, JSON.stringify(normalized, null, 2));

    return {
      success: true,
      normalized: normalized.length,
      path: queuePath,
      flights: normalized
    };
  }

  /**
   * Create standup summary
   */
  async createStandupSummary(response) {
    const summary = {
      timestamp: new Date().toISOString(),
      system_status: {
        router: response.ops?.router?.usedRoute || 'N/A',
        tests: response.ops?.tests ? `${response.ops.tests.passed}/${response.ops.tests.total}` : 'N/A',
        latency: response.ops?.latencyMs ? `${response.ops.latencyMs}ms` : 'N/A'
      },
      flights: {
        total: response.flights?.length || 0,
        published: response.flights?.filter(f => f.fareKind === 'published').length || 0,
        virtualInterline: response.flights?.filter(f => f.fareKind === 'virtualInterline').length || 0
      },
      actions_completed: response.notion?.actions?.length || 0,
      warnings: response.ops?.warnings || []
    };

    const summaryPath = 'artifacts/standup_summary.json';
    fs.writeFileSync(summaryPath, JSON.stringify(summary, null, 2));

    return {
      success: true,
      summary,
      path: summaryPath
    };
  }

  /**
   * Generate processing summary
   */
  async generateProcessingSummary(response) {
    const summary = {
      timestamp: new Date().toISOString(),
      response_structure: {
        has_search_plan: !!response.searchPlan,
        has_flights: !!response.flights && response.flights.length > 0,
        has_ops: !!response.ops,
        has_notion: !!response.notion
      },
      flight_data: {
        total_flights: response.flights?.length || 0,
        trip_type: response.searchPlan?.tripType || 'unknown',
        origin_candidates: response.searchPlan?.outbound?.originCandidates?.length || 0,
        destination_candidates: response.searchPlan?.outbound?.destinationCandidates?.length || 0
      },
      ops_data: {
        router_route: response.ops?.router?.usedRoute,
        router_fallback: response.ops?.router?.fallbackUsed,
        test_compliance: response.ops?.tests ? response.ops.tests.passed === response.ops.tests.total : false,
        latency_ms: response.ops?.latencyMs
      },
      notion_data: {
        actions_count: response.notion?.actions?.length || 0,
        has_mermaid: !!response.notion?.mermaid,
        mermaid_valid: response.notion?.mermaid?.lint?.status === 'ok'
      }
    };

    const summaryPath = 'artifacts/processing_summary.json';
    fs.writeFileSync(summaryPath, JSON.stringify(summary, null, 2));

    return summary;
  }

  // Placeholder methods for other actions
  async linkToBuiltAppsDb() { return { success: true, message: 'Built Apps DB linking simulated' }; }
  async enrichBuildTask() { return { success: true, message: 'Build task enrichment simulated' }; }
  async appendAcceptanceCriteria() { return { success: true, message: 'Acceptance criteria appending simulated' }; }
}

// Export for use in other scripts
export default NotionEnhancedIntegrationSimple;

// CLI usage
if (process.argv[2]) {
  const integration = new NotionEnhancedIntegrationSimple();
  const responseFile = process.argv[2];

  try {
    const aiResponse = JSON.parse(fs.readFileSync(responseFile, 'utf8'));
    const results = await integration.processEnhancedResponse(aiResponse);

    console.log('📊 Final Results Summary:');
    console.log(`   Router logged: ${results.router ? '✅' : '❌'}`);
    console.log(`   Tests processed: ${results.tests ? '✅' : '❌'}`);
    console.log(`   Actions executed: ${results.notionActions.length}`);
    console.log(`   Mermaid validated: ${results.mermaid?.lint?.status === 'ok' ? '✅' : results.mermaid ? '❌' : 'N/A'}`);

  } catch (error) {
    console.error('❌ Failed to process enhanced response:', error.message);
    process.exit(1);
  }
}
