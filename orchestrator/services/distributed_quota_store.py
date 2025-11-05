#!/usr/bin/env python3
"""
Distributed-Safe Quota Store (GitHub Compare-and-Swap)

This service implements the "Distributed-Safe Quota Store" pattern mandated
by the "CD Adversarial Assessment" and strategic plan.

It prevents race conditions by using the GitHub Contents Application
Programming Interface's "compare-and-swap" feature. It treats a file's
'sha' as a transactional lock, guaranteeing atomic updates even when
multiple agents execute in parallel.
"""

import os
import json
import base64
import time
import logging
import random
from typing import Optional, Dict, Any
from requests import Response
# This client provides the secure, authenticated API methods
from .github_app_client import GitHubAppClient

# --- Configuration ---
# The repository path where quota files will be stored.
QUOTA_BASE_PATH = os.getenv("QUOTA_BASE_PATH", ".github/agent_state/quotas")
MAX_CAS_RETRIES = 5 # Max attempts to resolve a compare-and-swap conflict

class DistributedQuotaStore:
    """
    Manages atomic, distributed-safe quota updates by using the
    GitHub file 'sha' as a compare-and-swap (CAS) key.
    """
    
    def __init__(self, client: GitHubAppClient, repo_full_name: str):
        if not client:
            raise ValueError("GitHubAppClient is required")
        if not repo_full_name:
            raise ValueError("repo_full_name (e.g., 'owner/repo') is required")

        self.client = client
        self.repo_full_name = repo_full_name
        logging.info(f"DistributedQuotaStore Initialized for {repo_full_name}")

    def _get_quota_file_path(self, resource_name: str) -> str:
        """Generates the standardized path for a quota file (e.g., daily)."""
        # Using a daily window for quotas
        today = time.strftime("%Y-%m-%d")
        return f"{QUOTA_BASE_PATH}/{resource_name}/{today}.json"

    def check_and_increment(self, resource_name: str, daily_limit: int) -> bool:
        """
        Atomically checks and increments a daily quota.
        This is the core "Read-Increment-Write (Compare-and-Swap)" loop.

        Returns:
            True if the quota was successfully checked AND incremented.
            False if the quota is already exceeded OR the update fails.
        """
        
        path = self._get_quota_file_path(resource_name)

        for attempt in range(MAX_CAS_RETRIES):
            try:
                # 1. READ: Get the current file content and its 'sha'
                file_data = self.client.get_file_contents(self.repo_full_name, path)
                current_sha = file_data["sha"] # Will be None if file doesn't exist
                
                if file_data["content"]:
                    quota = json.loads(file_data["content"])
                    current_usage = quota.get("count", 0)
                else:
                    # File not found, initialize new quota
                    quota = {}
                    current_usage = 0
                
                # 2. CHECK: Is the quota already exceeded?
                if current_usage >= daily_limit:
                    logging.warning(f"Quota EXCEEDED for {resource_name}. Used: {current_usage}/{daily_limit}")
                    return False # Quota is full. Fail fast.

                # 3. INCREMENT: Update the count *locally*
                quota["count"] = current_usage + 1
                quota["limit"] = daily_limit
                quota["last_updated_timestamp"] = int(time.time())
                new_content_str = json.dumps(quota, indent=2)
                
                # 4. WRITE (Compare-and-Swap)
                message = f"Autonomous Quota Increment: {resource_name} (Count: {quota['count']})"
                
                response: Response = self.client.update_file(
                    self.repo_full_name,
                    file_path=path,
                    new_content_str=new_content_str,
                    sha=current_sha  # Pass the original 'sha'
                )
                
                # --- Concurrency Handling ---
                
                if response.status_code in (200, 201):
                    # SUCCESS: Our write was accepted. The 'sha' matched.
                    logging.info(f"Quota incremented for {resource_name}. New count: {quota['count']}")
                    return True

                if response.status_code == 409:
                    # 409 CONFLICT: A race condition occurred.
                    # Another agent updated the file between our Read and Write.
                    # The 'sha' we sent did not match the server's 'sha'.
                    logging.warning(f"CAS Conflict (409) for {resource_name}. Retrying... (Attempt {attempt + 1})")
                    # Add jitter to avoid thundering herd
                    time.sleep(random.uniform(0.1, 0.5))
                    continue # Retry the entire Read-Increment-Write loop

                # Handle other potential HTTP errors
                response.raise_for_status()

            except Exception as e:
                logging.error(f"Failed to check/increment quota for {resource_name}: {e}")
                return False # Fail safe

        logging.error(f"FATAL: Quota store failed after {MAX_CAS_RETRIES} retries for {resource_name}.")
        return False # Failed after all retries
