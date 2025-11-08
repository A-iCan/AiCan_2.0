#!/usr/bin/env python3
"""
Automated Performance Trace Analysis using Gemini API
Task #552 - API Load Testing Automation
Correlation ID: cursor-1-analyze-trace-20251107T110000Z

Usage:
    python scripts/analyze-trace.py <trace-file.json>
"""

import json
import os
import sys
from pathlib import Path
from google import generativeai as genai

def extract_metrics(trace_data: dict) -> dict:
    """Extract key performance metrics from trace data"""
    metadata = trace_data.get('metadata', {})
    
    return {
        'total_requests': metadata.get('totalRequests', 0),
        'successful': metadata.get('successful', 0),
        'failed': metadata.get('failed', 0),
        'avg_latency': metadata.get('avgLatency', 0),
        'p95_latency': metadata.get('p95Latency', 0),
        'p99_latency': metadata.get('p99Latency', 0),
        'throughput': metadata.get('throughput', 0),
        'success_rate': (metadata.get('successful', 0) / metadata.get('totalRequests', 1)) * 100
    }

def analyze_trace(trace_file: str) -> dict:
    """Analyze performance trace using Gemini API"""
    
    # Load trace data
    print(f'📂 Loading trace file: {trace_file}')
    with open(trace_file, 'r') as f:
        trace_data = json.load(f)
    
    # Extract metrics
    metrics = extract_metrics(trace_data)
    
    print('📊 Extracted metrics:')
    print(f'   Total requests: {metrics["total_requests"]}')
    print(f'   Successful: {metrics["successful"]}')
    print(f'   Failed: {metrics["failed"]}')
    print(f'   Avg latency: {metrics["avg_latency"]}ms')
    print(f'   P95 latency: {metrics["p95_latency"]}ms')
    print(f'   P99 latency: {metrics["p99_latency"]}ms')
    print(f'   Throughput: {metrics["throughput"]} req/s')
    print(f'   Success rate: {metrics["success_rate"]:.2f}%')
    
    # Configure Gemini API
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        raise ValueError('GEMINI_API_KEY environment variable not set')
    
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-pro')
    except Exception as e:
        raise ValueError(f'Failed to configure Gemini API: {str(e)}')
    
    # Prepare trace events (sample first 200 for analysis)
    trace_events = trace_data.get('traceEvents', [])[:200]
    
    # Create analysis prompt
    prompt = f"""
Analyze this performance trace from an automated load test of 100 API requests to /api/v1/arrangement/suggest endpoint.

Performance Metrics:
- Total requests: {metrics['total_requests']}
- Successful: {metrics['successful']}
- Failed: {metrics['failed']}
- Average latency: {metrics['avg_latency']}ms
- P95 latency: {metrics['p95_latency']}ms
- P99 latency: {metrics['p99_latency']}ms
- Throughput: {metrics['throughput']} req/s
- Success rate: {metrics['success_rate']:.2f}%

Trace Events Sample (first 200 events):
{json.dumps(trace_events, indent=2)}

Please provide a comprehensive analysis answering:

1. **Bottleneck Identification:**
   - What is the main bottleneck in the API response?
   - Which functions or operations are taking the longest?
   - Are there any blocking operations?

2. **Performance Issues:**
   - Are there any memory leaks or excessive memory allocations?
   - Are there any unnecessary re-renders or DOM updates?
   - Are there any network-related bottlenecks?

3. **Scalability Analysis:**
   - Can this API handle 1000 concurrent requests?
   - What would break first under high load?
   - What are the critical performance bottlenecks?

4. **Optimization Recommendations:**
   - What specific optimizations do you recommend?
   - Which functions should be optimized first?
   - Should we add memoization or caching?
   - Are there any async/await improvements needed?
   - What database or API optimizations are recommended?

5. **Code-Level Suggestions:**
   - Provide specific code-level optimization suggestions
   - Include example code snippets if applicable
   - Prioritize optimizations by impact (high/medium/low)

Format your response as JSON with the following structure:
{{
  "bottlenecks": [
    {{
      "name": "bottleneck name",
      "description": "description",
      "impact": "high|medium|low",
      "location": "file/function name"
    }}
  ],
  "optimizations": [
    {{
      "name": "optimization name",
      "description": "description",
      "impact": "high|medium|low",
      "effort": "low|medium|high",
      "code_suggestion": "code snippet or description"
    }}
  ],
  "scalability_assessment": {{
    "can_handle_1000": true|false,
    "breaking_point": "description",
    "critical_bottlenecks": ["list"]
  }},
  "summary": "overall summary"
}}
"""
    
    print('\n🤖 Sending trace to Gemini API for analysis...')
    
    max_retries = 3
    retry_delay = 2  # seconds
    
    for attempt in range(max_retries):
        try:
            response = model.generate_content(prompt)
            
            if not response or not hasattr(response, 'text'):
                raise ValueError('Invalid response from Gemini API - missing text attribute')
            
            analysis_text = response.text
            
            if not analysis_text or len(analysis_text.strip()) == 0:
                raise ValueError('Empty response from Gemini API')
            
            # Try to parse as JSON (Gemini might wrap in markdown)
            if '```json' in analysis_text:
                analysis_text = analysis_text.split('```json')[1].split('```')[0]
            elif '```' in analysis_text:
                analysis_text = analysis_text.split('```')[1].split('```')[0]
            
            analysis_text = analysis_text.strip()
            
            if not analysis_text:
                raise ValueError('No JSON content found in Gemini API response')
            
            analysis = json.loads(analysis_text)
            
            # Validate analysis structure
            if not isinstance(analysis, dict):
                raise ValueError('Analysis result is not a dictionary')
            
            if 'bottlenecks' not in analysis and 'optimizations' not in analysis:
                raise ValueError('Analysis result missing required fields (bottlenecks or optimizations)')
            
            print('✅ Analysis complete!')
            
            # Save analysis results
            trace_dir = Path(trace_file).parent
            analysis_file = trace_dir / f'analysis-{Path(trace_file).stem}.json'
            
            try:
                with open(analysis_file, 'w') as f:
                    json.dump({
                        'timestamp': trace_data.get('timestamp'),
                        'correlationId': trace_data.get('correlationId'),
                        'metrics': metrics,
                        'analysis': analysis
                    }, f, indent=2)
                
                print(f'💾 Analysis saved to: {analysis_file}')
            except Exception as e:
                raise ValueError(f'Failed to save analysis file: {str(e)}')
            
            return analysis
            
        except json.JSONDecodeError as e:
            error_msg = f'Failed to parse JSON from Gemini API response: {str(e)}'
            if attempt < max_retries - 1:
                print(f'⚠️  {error_msg} (attempt {attempt + 1}/{max_retries}, retrying...)')
                import time
                time.sleep(retry_delay * (attempt + 1))  # Exponential backoff
                continue
            else:
                print(f'❌ {error_msg}')
                print(f'Response text (first 500 chars): {analysis_text[:500] if "analysis_text" in locals() else "N/A"}')
                raise ValueError(error_msg)
        except ValueError as e:
            # Check for specific API error codes
            error_str = str(e).lower()
            if '401' in error_str or 'unauthorized' in error_str:
                raise ValueError('Gemini API authentication failed (401) - check GEMINI_API_KEY')
            elif '429' in error_str or 'rate limit' in error_str or 'quota' in error_str:
                if attempt < max_retries - 1:
                    print(f'⚠️  Rate limit exceeded (attempt {attempt + 1}/{max_retries}, retrying in {retry_delay * (attempt + 1)}s...)')
                    import time
                    time.sleep(retry_delay * (attempt + 1))  # Exponential backoff
                    continue
                else:
                    raise ValueError('Gemini API rate limit exceeded (429) - quota exhausted')
            elif '500' in error_str or 'server error' in error_str:
                if attempt < max_retries - 1:
                    print(f'⚠️  Server error (attempt {attempt + 1}/{max_retries}, retrying in {retry_delay * (attempt + 1)}s...)')
                    import time
                    time.sleep(retry_delay * (attempt + 1))  # Exponential backoff
                    continue
                else:
                    raise ValueError('Gemini API server error (500) - service unavailable')
            else:
                # Non-retryable error
                print(f'❌ Error analyzing trace: {e}')
                if 'response' in locals() and hasattr(response, 'text'):
                    print(f'Response text (first 500 chars): {response.text[:500]}')
                raise ValueError(f'Error analyzing trace: {str(e)}')
        except Exception as e:
            error_msg = f'Unexpected error analyzing trace: {str(e)}'
            print(f'❌ {error_msg}')
            if 'response' in locals() and hasattr(response, 'text'):
                print(f'Response text (first 500 chars): {response.text[:500]}')
            raise ValueError(error_msg)

def main():
    if len(sys.argv) < 2:
        print('Usage: python scripts/analyze-trace.py <trace-file.json>')
        sys.exit(1)
    
    trace_file = sys.argv[1]
    
    if not os.path.exists(trace_file):
        print(f'❌ Trace file not found: {trace_file}')
        sys.exit(1)
    
    try:
        analysis = analyze_trace(trace_file)
        
        print('\n📊 Analysis Summary:')
        print(f'   Bottlenecks identified: {len(analysis.get("bottlenecks", []))}')
        print(f'   Optimizations recommended: {len(analysis.get("optimizations", []))}')
        print(f'\n💡 Next step: Run generate-optimizations.py to implement optimizations')
        
    except Exception as e:
        print(f'❌ Analysis failed: {e}')
        sys.exit(1)

if __name__ == '__main__':
    main()

