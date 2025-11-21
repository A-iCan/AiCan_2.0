"""Cloud provider detection for AiCan CLI"""

import os
from typing import Literal


def detect_cloud_provider() -> Literal["aws", "gcp", "azure", "local"]:
    """Detect which cloud provider the system is running on.

    Returns:
        str: Cloud provider name ('aws', 'gcp', 'azure', or 'local')
    """
    # Check for GCP
    if os.path.exists("/var/run/secrets/kubernetes.io/serviceaccount"):
        return "gcp"

    # Check for AWS
    if os.environ.get("AWS_EXECUTION_ENV"):
        return "aws"

    # Check for Azure
    if os.environ.get("WEBSITE_INSTANCE_ID"):
        return "azure"

    # Default to local
    return "local"
