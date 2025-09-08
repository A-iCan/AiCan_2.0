import fs from 'fs';
import { Client } from '@notionhq/client';

// Initialize Notion client
const notion = new Client({
  auth: process.env.NOTION_TOKEN,
});

class NotionEnhancedIntegration {
  constructor() {
    this.builtAppsDbId = process.env.NOTION_BUILT_APPS_DB_ID;
    this.changelogDbId = process.env.NOTION_CHANGELOG_DB_ID;
  }

  /**
   * Process enhanced AI Studio response with ops and notion blocks
   */
  async processEnhancedResponse(aiResponse) {
    try {
      // Validate required structure
      if (!aiResponse.ops || !aiResponse.notion) {
        throw new Error('Missing required ops or notion blocks in AI response');
      }

      const results = {
        router: await this.processRouterOps(aiResponse.ops.router),
        tests: await this.processTestResults(aiResponse.ops.tests),
        notionActions: await this.executeNotionActions(aiResponse.notion.actions, aiResponse),
        mermaid: await this.processMermaidDiagram(aiResponse.notion.mermaid)
      };

      return results;
    } catch (error) {
      console.error('Enhanced integration error:', error);
      throw error;
    }
  }

  /**
   * Process router operations and log fallback usage
   */
  async processRouterOps(routerOps) {
    if (!routerOps) return null;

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

    console.log(`Router: ${routerOps.usedRoute}${routerOps.stdoutNote}`);
    return routerLog;
  }

  /**
   * Process test results and update compliance tracking
   */
  async processTestResults(testOps) {
    if (!testOps) return null;

    const complianceStatus = {
      timestamp: testOps.timestamp,
      suite: testOps.suite,
      passed: testOps.passed,
      total: testOps.total,
      passRate: ((testOps.passed / testOps.total) * 100).toFixed(1) + '%',
      compliant: testOps.passed === testOps.total
    };

    // Update compliance report
    const compliancePath = 'artifacts/compliance_tracking.json';
    const existingCompliance = fs.existsSync(compliancePath) ?
      JSON.parse(fs.readFileSync(compliancePath, 'utf8')) : { history: [] };

    existingCompliance.latest = complianceStatus;
    existingCompliance.history.push(complianceStatus);
    fs.writeFileSync(compliancePath, JSON.stringify(existingCompliance, null, 2));

    console.log(`Tests: ${testOps.passed}/${testOps.total} (${complianceStatus.passRate})`);
    return complianceStatus;
  }

  /**
   * Execute Notion actions based on AI response
   */
  async executeNotionActions(actions, fullResponse) {
    if (!actions || !Array.isArray(actions)) return [];

    const results = [];

    for (const action of actions) {
      try {
        switch (action) {
          case 'createChangelogEntry':
            const changelogResult = await this.createChangelogEntry(fullResponse);
            results.push({ action, result: changelogResult });
            break;

          case 'normalizeQueue':
            const queueResult = await this.normalizeFlightQueue(fullResponse.flights);
            results.push({ action, result: queueResult });
            break;

          case 'linkSourceApp':
            const linkResult = await this.linkToBuiltAppsDb(fullResponse);
            results.push({ action, result: linkResult });
            break;

          case 'enrichBuildTask':
            const taskResult = await this.enrichBuildTask(fullResponse);
            results.push({ action, result: taskResult });
            break;

          case 'appendAcceptanceCriteria':
            const criteriaResult = await this.appendAcceptanceCriteria(fullResponse);
            results.push({ action, result: criteriaResult });
            break;

          case 'standupSummary':
            const summaryResult = await this.createStandupSummary(fullResponse);
            results.push({ action, result: summaryResult });
            break;

          default:
            console.warn(`Unknown action: ${action}`);
            results.push({ action, result: { error: 'Unknown action' } });
        }
      } catch (error) {
        console.error(`Error executing ${action}:`, error);
        results.push({ action, result: { error: error.message } });
      }
    }

    return results;
  }

  /**
   * Process Mermaid diagram and create embed URL
   */
  async processMermaidDiagram(mermaidOps) {
    if (!mermaidOps) return null;

    try {
      // Validate diagram syntax (basic check)
      const diagram = mermaidOps.diagram;
      if (!diagram.startsWith('flowchart TD')) {
        return {
          ...mermaidOps,
          lint: {
            status: 'error',
            message: 'Diagram must start with "flowchart TD"'
          }
        };
      }

      // Check for raw newlines in labels (common parse error)
      const hasRawNewlines = diagram.includes('[') &&
        diagram.split('[').some(part =>
          part.includes(']') && part.split(']')[0].includes('\n')
        );

      if (hasRawNewlines) {
        return {
          ...mermaidOps,
          lint: {
            status: 'error',
            message: 'Raw newlines detected in node labels. Use <br/> instead.'
          }
        };
      }

      // Generate embed URL if not provided
      let embedUrl = mermaidOps.embedUrl;
      if (!embedUrl) {
        const encoded = Buffer.from(diagram).toString('base64');
        embedUrl = `https://mermaid.ink/svg/${encoded}`;
      }

      return {
        diagram,
        embedUrl,
        lint: {
          status: 'ok',
          message: 'Diagram syntax validated'
        }
      };
    } catch (error) {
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
   * Create changelog entry in Notion
   */
  async createChangelogEntry(response) {
    if (!this.changelogDbId) {
      return { success: false, error: 'NOTION_CHANGELOG_DB_ID not configured' };
    }

    try {
      const page = await notion.pages.create({
        parent: { database_id: this.changelogDbId },
        properties: {
          Name: {
            title: [{
              text: {
                content: `Flight Search Update - ${new Date().toLocaleDateString()}`
              }
            }]
          },
          Status: {
            select: {
              name: response.ops?.tests?.compliant ? 'Completed' : 'In Progress'
            }
          },
          Type: {
            select: {
              name: 'Enhancement'
            }
          }
        },
        children: [
          {
            object: 'block',
            type: 'heading_2',
            heading_2: {
              rich_text: [{
                type: 'text',
                text: { content: 'Flight Search Results' }
              }]
            }
          },
          {
            object: 'block',
            type: 'paragraph',
            paragraph: {
              rich_text: [{
                type: 'text',
                text: { content: `Found ${response.flights?.length || 0} flight options` }
              }]
            }
          }
        ]
      });

      return { success: true, pageId: page.id };
    } catch (error) {
      return { success: false, error: error.message };
    }
  }

  /**
   * Normalize flight search queue
   */
  async normalizeFlightQueue(flights) {
    if (!flights || !Array.isArray(flights)) {
      return { success: false, error: 'No flights data provided' };
    }

    const normalized = flights.map(flight => ({
      origin: flight.origin,
      destination: flight.destination,
      departureTime: flight.departureTime,
      arrivalTime: flight.arrivalTime,
      price: flight.price,
      airline: flight.airline,
      meetsWindows: flight.meetsWindows,
      mctOk: flight.mctOk
    }));

    // Save normalized queue
    const queuePath = 'artifacts/normalized_flight_queue.json';
    fs.writeFileSync(queuePath, JSON.stringify(normalized, null, 2));

    return {
      success: true,
      normalized: normalized.length,
      path: queuePath
    };
  }

  /**
   * Link to Built Apps database
   */
  async linkToBuiltAppsDb(response) {
    return { success: true, message: 'Built Apps DB linking simulated' };
  }

  /**
   * Enrich build task
   */
  async enrichBuildTask(response) {
    return { success: true, message: 'Build task enrichment simulated' };
  }

  /**
   * Append acceptance criteria
   */
  async appendAcceptanceCriteria(response) {
    return { success: true, message: 'Acceptance criteria appending simulated' };
  }

  /**
   * Create standup summary
   */
  async createStandupSummary(response) {
    const summary = {
      timestamp: new Date().toISOString(),
      router: response.ops?.router?.usedRoute,
      tests: `${response.ops?.tests?.passed}/${response.ops?.tests?.total}`,
      flights: response.flights?.length || 0,
      actions: response.notion?.actions?.length || 0
    };

    const summaryPath = 'artifacts/standup_summary.json';
    fs.writeFileSync(summaryPath, JSON.stringify(summary, null, 2));

    return { success: true, summary, path: summaryPath };
  }
}

// Export for use in other scripts
export default NotionEnhancedIntegration;

// CLI usage
if (process.argv[2]) {
  const integration = new NotionEnhancedIntegration();
  const responseFile = process.argv[2];

  try {
    const aiResponse = JSON.parse(fs.readFileSync(responseFile, 'utf8'));
    const results = await integration.processEnhancedResponse(aiResponse);
    console.log('Enhanced integration results:', JSON.stringify(results, null, 2));
  } catch (error) {
    console.error('Failed to process enhanced response:', error);
    process.exit(1);
  }
}
