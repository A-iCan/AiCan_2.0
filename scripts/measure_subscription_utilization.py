```python
import subprocess
import os
import json
import re
import logging
from typing import Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


def measure_subscription_utilization() -> Dict[str, Any]:
    """
    Measures the utilization of various services and resources associated with a subscription,
    including Gemini API availability, Claude SDK agent usage, and GitHub Actions usage.

    Returns:
        A dictionary containing utilization metrics for each service, including:
            - gemini_api_available (bool): Indicates whether the Gemini API is accessible and configured.
            - claude_agent_count (int): The number of running Claude SDK agents detected.
            - github_actions_usage (dict): A dictionary containing information about GitHub Actions usage.
              This dictionary will contain `workflow_files_found` (bool) and `runs` which is the count of workflow runs
            - errors (list): A list of error messages encountered during the measurement process.

    Raises:
        Exception: If any unexpected error occurs during the measurement process.  The errors are also captured and
                   reported in the return dictionary.

    Example:
        metrics = measure_subscription_utilization()
        print(json.dumps(metrics, indent=4))
    """

    metrics: Dict[str, Any] = {
        "gemini_api_available": False,
        "claude_agent_count": 0,
        "github_actions_usage": {"workflow_files_found": False, "runs": 0},
        "errors": []
    }

    try:
        # 1. Check Gemini API availability (Placeholder - requires actual Gemini API check)
        try:
            # Replace this with actual Gemini API connectivity check
            # For example, try to import and initialize the API client.
            # If it succeeds, set gemini_api_available to True.
            # If an exception is raised (e.g., import error, invalid credentials),
            # set gemini_api_available to False and log the error.

            # Placeholder:  Assuming API key is stored in environment variable GEMINI_API_KEY
            api_key = os.environ.get("GEMINI_API_KEY")
            if api_key:
                metrics["gemini_api_available"] = True  # Simulate API is available
            else:
                metrics["gemini_api_available"] = False
                metrics["errors"].append("Gemini API key not found in environment variables.")

            # Example of a more robust check (replace with actual Gemini API check):
            # from google.generativeai import GenerativeModel
            # try:
            #    model = GenerativeModel('gemini-pro') # Replace with your desired model
            #    response = model.generate_content("Hello")
            #    if response.text:
            #         metrics["gemini_api_available"] = True
            #    else:
            #         metrics["gemini_api_available"] = False
            #         metrics["errors"].append("Gemini API is available but unable to generate content. Check model configuration.")
            # except Exception as e:
            #         metrics["gemini_api_available"] = False
            #         metrics["errors"].append(f"Gemini API not available or misconfigured: {e}")



        except Exception as e:
            metrics["gemini_api_available"] = False
            metrics["errors"].append(f"Error checking Gemini API availability: {e}")
            logging.error(f"Error checking Gemini API availability: {e}")

        # 2. Count running Claude SDK agents
        try:
            process = subprocess.Popen(['ps', 'aux'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            stdout, stderr = process.communicate()

            if stderr:
                logging.warning(f"Error running ps aux: {stderr.decode()}")
            else:
                output = stdout.decode()
                claude_agent_count = output.count('research_agent_sdk')
                metrics["claude_agent_count"] = claude_agent_count
        except Exception as e:
            metrics["errors"].append(f"Error counting Claude SDK agents: {e}")
            logging.error(f"Error counting Claude SDK agents: {e}")

        # 3. Check GitHub Actions usage
        try:
            workflow_dir = ".github/workflows/"
            if os.path.exists(workflow_dir) and os.path.isdir(workflow_dir):
                metrics["github_actions_usage"]["workflow_files_found"] = True
                run_count = 0
                for filename in os.listdir(workflow_dir):
                    if filename.endswith(".yml") or filename.endswith(".yaml"):
                        try:
                            with open(os.path.join(workflow_dir, filename), 'r') as f:
                                content = f.read()
                                run_count += content.count('on:')  # simple approximation
                        except Exception as e:
                            metrics["errors"].append(f"Error reading workflow file {filename}: {e}")
                            logging.warning(f"Error reading workflow file {filename}: {e}")

                metrics["github_actions_usage"]["runs"] = run_count
            else:
                metrics["github_actions_usage"]["workflow_files_found"] = False
                logging.info("GitHub Actions workflow directory not found.")


        except Exception as e:
            metrics["errors"].append(f"Error checking GitHub Actions usage: {e}")
            logging.error(f"Error checking GitHub Actions usage: {e}")

    except Exception as e:
        metrics["errors"].append(f"Unexpected error during utilization measurement: {e}")
        logging.exception(f"Unexpected error during utilization measurement: {e}")
        raise  # Re-raise the exception to signal a critical failure.

    return metrics
```