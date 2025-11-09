#!/usr/bin/env python3
"""
Focused test to identify remaining workflow system issues
"""

import asyncio
import json
import logging
import os
import sqlite3
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from aican_workflow_engine import (
    WorkflowEngine,
    WorkflowDefinition,
    WorkflowExecution,
    WorkflowStatus,
    TaskType,
    TriggerType,
    WorkflowTask,
    WorkflowTrigger,
    create_workflow_engine
)

logging.basicConfig(level=logging.ERROR)  # Suppress most logging

class FocusedWorkflowTest(unittest.IsolatedAsyncioTestCase):
    """Focused test to identify specific failing patterns"""
    
    async def asyncSetUp(self):
        """Set up test environment"""
        self.test_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.test_db.close()
        
        self.engine = await create_workflow_engine({
            'database_path': self.test_db.name,
            'retention_days': 1
        })
    
    async def asyncTearDown(self):
        """Clean up test environment"""
        await self.engine.shutdown()
        os.unlink(self.test_db.name)
    
    async def test_basic_workflow_execution(self):
        """Test basic workflow execution that should always work"""
        yaml_content = """
id: basic_test
name: Basic Test
description: Basic test workflow
requires_approval: false
tasks:
  - id: basic_task
    name: Basic Task
    type: wait
    parameters:
      duration: 0.01
"""
        try:
            workflow_id = await self.engine.create_workflow_from_yaml(yaml_content)
            self.assertIsNotNone(workflow_id)
            
            execution_id = await self.engine.start_workflow(workflow_id)
            self.assertIsNotNone(execution_id)
            
            # Wait for completion with timeout
            for _ in range(100):
                execution = self.engine.get_execution(execution_id)
                if execution is None:
                    await asyncio.sleep(0.01)
                    continue
                    
                if execution.status in [WorkflowStatus.COMPLETED, WorkflowStatus.FAILED]:
                    break
                await asyncio.sleep(0.01)
            
            execution = self.engine.get_execution(execution_id)
            self.assertIsNotNone(execution, "Execution should not be None")
            
            if execution:
                print(f"Status: {execution.status}")
                print(f"Approval: {execution.approval_status}")
                print(f"Tasks completed: {len(execution.completed_tasks)}")
                print(f"Tasks failed: {len(execution.failed_tasks)}")
                print(f"Error: {execution.error}")
                
            self.assertEqual(execution.status, WorkflowStatus.COMPLETED)
            
        except Exception as e:
            print(f"Test failed with error: {e}")
            raise
    
    async def test_approval_workflow(self):
        """Test approval workflow behavior"""
        yaml_content = """
id: approval_test
name: Approval Test
description: Test approval workflow
requires_approval: true
tasks:
  - id: approval_task
    name: Approval Task
    type: wait
    parameters:
      duration: 0.01
"""
        try:
            workflow_id = await self.engine.create_workflow_from_yaml(yaml_content)
            execution_id = await self.engine.start_workflow(workflow_id)
            
            # Brief wait for execution to be created
            await asyncio.sleep(0.01)
            
            execution = self.engine.get_execution(execution_id)
            self.assertIsNotNone(execution, "Execution should not be None")
            
            if execution:
                print(f"Approval Status: {execution.approval_status}")
                print(f"Approved By: {execution.approved_by}")
                print(f"Status: {execution.status}")
                
        except Exception as e:
            print(f"Approval test failed with error: {e}")
            raise

if __name__ == '__main__':
    unittest.main(verbosity=2)