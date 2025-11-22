"""
Cloud platform detection module.

Detects which cloud platform the application is running on
(AWS, GCP, Azure, or on-premises).
"""


def detect_cloud_provider() -> str:
    """
    Detect the current cloud provider.

    Returns:
        str: Cloud provider name ('aws', 'gcp', 'azure', or 'on-premises')
    """
    # TODO: Implement actual cloud detection logic
    return "on-premises"


def is_aws() -> bool:
    """Check if running on AWS."""
    return detect_cloud_provider() == "aws"


def is_gcp() -> bool:
    """Check if running on Google Cloud."""
    return detect_cloud_provider() == "gcp"


def is_azure() -> bool:
    """Check if running on Azure."""
    return detect_cloud_provider() == "azure"
