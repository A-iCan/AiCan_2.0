import unittest
from unittest.mock import patch, MagicMock
import json
import base64
from datetime import date
import urllib.error

# Add the project root to the path to allow imports.
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

from aican.orchestrator import subscription_router

class TestSubscriptionRouter(unittest.TestCase):

    @patch('aican.orchestrator.subscription_router.gh_api')
    def test_ensure_quota_new_file(self, mock_gh_api):
        """Test that a new quota file is created correctly."""
        # Simulate 404 for the initial GET
        mock_gh_api.side_effect = [
            urllib.error.HTTPError("url", 404, "Not Found", {}, None),
            (None, None)  # For the PUT call
        ]

        result = subscription_router.ensure_quota('jules_tasks', 300)
        self.assertTrue(result)

        # Verify that gh_api was called to create the file
        self.assertEqual(mock_gh_api.call_count, 2)
        call_args = mock_gh_api.call_args[0]
        self.assertEqual(call_args[1], 'PUT')

        # Decode the content to check if it's correct
        put_data = mock_gh_api.call_args[1]['data']
        content_b64 = put_data['content']
        content_str = base64.b64decode(content_b64).decode('utf-8')
        content_json = json.loads(content_str)

        self.assertIn('metadata', content_json)
        self.assertIn('jules_tasks', content_json)
        self.assertEqual(content_json['jules_tasks']['used'], 1)
        self.assertEqual(content_json['jules_tasks']['limit'], 300)

    @patch('aican.orchestrator.subscription_router.gh_api')
    def test_ensure_quota_increment(self, mock_gh_api):
        """Test that an existing quota is incremented correctly."""
        # Initial quota data
        initial_content = {
            "metadata": {"date": date.today().isoformat()},
            "jules_tasks": {"used": 5, "limit": 300}
        }
        initial_content_b64 = base64.b64encode(json.dumps(initial_content).encode('utf-8')).decode('ascii')

        # Simulate a successful GET, followed by a successful PUT
        mock_gh_api.side_effect = [
            ({"sha": "some_sha", "content": initial_content_b64}, None),
            (None, None)
        ]

        result = subscription_router.ensure_quota('jules_tasks', 300)
        self.assertTrue(result)

        # Verify the PUT call
        put_call_args = mock_gh_api.call_args[1]['data']
        content_b64 = put_call_args['content']
        content_json = json.loads(base64.b64decode(content_b64).decode('utf-8'))

        self.assertEqual(content_json['jules_tasks']['used'], 6)

    @patch('aican.orchestrator.subscription_router.gh_api')
    def test_ensure_quota_exhausted(self, mock_gh_api):
        """Test that the quota is reported as exhausted when the limit is reached."""
        initial_content = {
            "metadata": {"date": date.today().isoformat()},
            "jules_tasks": {"used": 300, "limit": 300}
        }
        initial_content_b64 = base64.b64encode(json.dumps(initial_content).encode('utf-8')).decode('ascii')

        mock_gh_api.return_value = ({"sha": "some_sha", "content": initial_content_b64}, None)

        result = subscription_router.ensure_quota('jules_tasks', 300)
        self.assertFalse(result)

    @patch('aican.orchestrator.subscription_router.gh_api')
    def test_get_daily_quota_summary(self, mock_gh_api):
        """Test that the quota summary is retrieved and parsed correctly."""
        summary_content = {
            "metadata": {"date": date.today().isoformat()},
            "jules_tasks": {"used": 10, "limit": 300},
            "metered_usd_cents": {"used": 50, "limit": 1000}
        }
        summary_content_b64 = base64.b64encode(json.dumps(summary_content).encode('utf-8')).decode('ascii')

        mock_gh_api.return_value = ({"sha": "some_sha", "content": summary_content_b64}, None)

        summary = subscription_router.get_daily_quota_summary()
        self.assertEqual(summary, summary_content)

if __name__ == '__main__':
    unittest.main()
