
# n8n and LangGraph Integration Test Report

## Executive Summary
- **Total Tests**: 6
- **Passed**: 5
- **Failed**: 1
- **Success Rate**: 83.3%
- **Total Execution Time**: 8.31 seconds
- **Average Test Duration**: 1.38 seconds

## Test Results

### ✅ n8n Connection Test
- **Status**: passed
- **Duration**: 0.15s
- **Message**: Successfully connected to n8n and found 3 workflows
- **Details**:
  - workflows: 3
  - connection_time: 0.1503593921661377

### ✅ LangGraph Orchestration Test
- **Status**: passed
- **Duration**: 0.03s
- **Message**: Graph executed successfully with 0.90 confidence
- **Details**:
  - graph_id: graph_1754481192
  - execution_time: 0.0285491943359375
  - confidence: 0.9
  - phases_completed: 5

### ✅ n8n Workflow Execution Test
- **Status**: passed
- **Duration**: 1.50s
- **Message**: Successfully executed 3 different workflow types
- **Details**:
  - workflows_executed: 3
  - total_n8n_duration: 1420
  - workflow_types: ['orchestration', 'data_processing', 'aggregation']

### ✅ Integrated Workflow Test
- **Status**: passed
- **Duration**: 1.53s
- **Message**: Complete integrated workflow executed successfully in 1.53s
- **Details**:
  - workflow_id: integrated_1754481193
  - execution_time: 1.5308175086975098
  - overall_confidence: 0.895
  - langgraph_phases: 5
  - n8n_workflows: 3
  - recommendations_count: 3

### ✅ Performance Benchmark Test
- **Status**: passed
- **Duration**: 1.53s
- **Message**: Performance benchmarks met: 100.0% success rate, 1.53s avg time
- **Details**:
  - total_workflows: 5
  - successful_workflows: 5
  - failed_workflows: 0
  - success_rate: 1.0
  - average_execution_time: 1.5311203479766846
  - concurrent_execution_time: 1.5312798023223877
  - average_confidence: 0.8949999999999999

### ❌ Error Handling and Recovery Test
- **Status**: failed
- **Duration**: 3.56s
- **Message**: Error handling test failed: Not all errors handled properly

## Performance Analysis

✅ **Good Performance**: Most systems working well with minor issues.

## Recommendations

- Address failed test cases before production deployment
- Review error handling mechanisms
- Optimize performance for identified bottlenecks
