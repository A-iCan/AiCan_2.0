const fs = require('fs');

const TASK_CATEGORIES = [
  {
    name: "Performance Optimization",
    templates: [
      "Optimize {component} API response time to <{target}ms P95",
      "Reduce {component} memory usage by {percent}%",
      "Implement caching for {component} to reduce database queries",
      "Add database indexing for {component} queries",
      "Optimize {component} bundle size by {percent}%"
    ]
  },
  {
    name: "Code Quality",
    templates: [
      "Add comprehensive tests for {component} (target: 90% coverage)",
      "Refactor {component} to reduce cyclomatic complexity",
      "Add TypeScript types for {component} API",
      "Implement error handling for {component}",
      "Add input validation for {component}"
    ]
  },
  {
    name: "Documentation",
    templates: [
      "Document {component} API endpoints with OpenAPI spec",
      "Add usage examples for {component}",
      "Create troubleshooting guide for {component}",
      "Add inline code comments for {component}",
      "Create architecture diagram for {component}"
    ]
  },
  {
    name: "Infrastructure",
    templates: [
      "Set up monitoring alerts for {component}",
      "Add health check endpoint for {component}",
      "Implement graceful shutdown for {component}",
      "Add rate limiting for {component}",
      "Configure logging for {component}"
    ]
  },
  {
    name: "Security",
    templates: [
      "Add authentication for {component} API",
      "Implement input sanitization for {component}",
      "Add CORS configuration for {component}",
      "Audit dependencies for {component}",
      "Add security headers for {component}"
    ]
  }
];

const COMPONENTS = [
  "BSX API", "Jules Bot Integration", "Team Bus", "Vercel Deployment",
  "GitHub Actions", "Agent Registry", "SQLite Database", "Frontend Components",
  "API Middleware", "Authentication System", "Monitoring Dashboard", "Task Queue"
];

function generateTasks(count) {
  const tasks = [];
  for (let i = 0; i < count; i++) {
    const category = TASK_CATEGORIES[i % TASK_CATEGORIES.length];
    const template = category.templates[i % category.templates.length];
    const component = COMPONENTS[i % COMPONENTS.length];

    const task = {
      id: `TASK-${String(i + 1).padStart(4, '0')}`,
      title: template
        .replace('{component}', component)
        .replace('{target}', String(200 + (i % 300)))
        .replace('{percent}', String(10 + (i % 30))),
      category: category.name,
      priority: i < 50 ? "P1" : "P2",
      assigned_to: null,
      status: "pending",
      created_at: new Date().toISOString(),
      estimated_hours: 1 + (i % 4)
    };

    tasks.push(task);
  }

  return tasks;
}

const tasks = generateTasks(parseInt(process.argv[2] || '300'));
console.log(JSON.stringify(tasks, null, 2));
