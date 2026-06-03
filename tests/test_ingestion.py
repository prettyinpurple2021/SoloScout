import unittest
from unittest.mock import patch, MagicMock
from app.scheduler import fetch_subreddit_posts, SYSTEM_STATUS

class TestIngestion(unittest.TestCase):
    
    @patch('requests.get')
    def test_fetch_subreddit_posts_success(self, mock_get):
        # Mock successful API response from Reddit
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "children": [
                    {
                        "data": {
                            "id": "abc123",
                            "title": "Need help with billing automation",
                            "selftext": "Every month I manually send invoices...",
                            "author": "founder_john",
                            "permalink": "/r/solopreneur/comments/abc123",
                            "created_utc": 1679000000.0
                        }
                    }
                ]
            }
        }
        mock_get.return_value = mock_response
        
        posts = fetch_subreddit_posts("r/solopreneur")
        
        self.assertEqual(len(posts), 1)
        post_data = posts[0].get("data", {})
        self.assertEqual(post_data.get("id"), "abc123")
        self.assertEqual(post_data.get("title"), "Need help with billing automation")
        
    @patch('requests.get')
    @patch('time.sleep')  # Avoid waiting in unit tests
    def test_fetch_subreddit_posts_rate_limited(self, mock_sleep, mock_get):
        # Mock rate limit (429) then success
        mock_response_429 = MagicMock()
        mock_response_429.status_code = 429
        
        mock_response_200 = MagicMock()
        mock_response_200.status_code = 200
        mock_response_200.json.return_value = {
            "data": {
                "children": []
            }
        }
        
        mock_get.side_effect = [mock_response_429, mock_response_200]
        
        posts = fetch_subreddit_posts("r/solopreneur")
        
        self.assertEqual(posts, [])
        self.assertEqual(mock_get.call_count, 2)
        mock_sleep.assert_called_with(5.0)

if __name__ == '__main__':
    unittest.main()
