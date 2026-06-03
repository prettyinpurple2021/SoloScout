import unittest
import json
from unittest.mock import patch, MagicMock
from app.scheduler import clean_llm_json, run_cognitive_pipeline
from app.agent import SignalListModel, SignalModel

class TestCognitivePipeline(unittest.TestCase):
    
    def test_clean_llm_json_markdown_stripping(self):
        # Test clean_llm_json removes markdown indicators correctly
        dirty_json = "```json\n{\"signals\": []}\n```"
        cleaned = clean_llm_json(dirty_json)
        self.assertEqual(cleaned, "{\"signals\": []}")
        
        dirty_json_no_lang = "```\n{\"signals\": []}\n```"
        cleaned_no_lang = clean_llm_json(dirty_json_no_lang)
        self.assertEqual(cleaned_no_lang, "{\"signals\": []}")
        
        clean_json = "{\"signals\": []}"
        cleaned_already_clean = clean_llm_json(clean_json)
        self.assertEqual(cleaned_already_clean, "{\"signals\": []}")
        
    @patch('app.scheduler.adk_runner')
    def test_run_cognitive_pipeline_returns_signals(self, mock_runner):
        # Mock ADK Runner output
        mock_event = MagicMock()
        mock_event.content = json.dumps({
            "signals": [
                {
                    "id": "t3_abc123",
                    "title": "Invoicing Automation",
                    "original_title": "Is there any tool to auto-send invoices?",
                    "category": "Workflow Friction",
                    "summary": "User is frustrated manually creating and sending billing invoices each month.",
                    "pain_score": 8,
                    "source_url": "https://www.reddit.com/r/solopreneur/comments/abc123",
                    "timestamp": "2023-03-17T12:00:00Z",
                    "action_item": "Build a simple Stripe invoice scheduler widget."
                }
            ]
        })
        mock_runner.run.return_value = [mock_event]
        
        signals = run_cognitive_pipeline(
            post_id="t3_abc123",
            title="Is there any tool to auto-send invoices?",
            selftext="I spend hours every month manually filling details...",
            author="solofounder99",
            permalink="/r/solopreneur/comments/abc123",
            created_utc=1679000000.0
        )
        
        self.assertEqual(len(signals), 1)
        sig = signals[0]
        self.assertEqual(sig["original_post_id"], "t3_abc123")
        self.assertEqual(sig["title"], "Invoicing Automation")
        self.assertEqual(sig["category"], "Workflow Friction")
        self.assertEqual(sig["pain_score"], 8)
        self.assertEqual(sig["action_item"], "Build a simple Stripe invoice scheduler widget.")

if __name__ == '__main__':
    unittest.main()
