import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, MagicMock
from app.cache import is_duplicate, register_post
from app.database import ScoutedSignal

class TestDeduplication(unittest.TestCase):
    
    @patch('app.cache.get_redis_client')
    def test_is_duplicate_in_database_fallback(self, mock_get_redis):
        # Force Redis to be unreachable (returns None)
        mock_get_redis.return_value = None
        
        # Mock SQLite Database Session
        mock_db = MagicMock()
        
        # 1. Test when the post DOES NOT exist in the database (not duplicate)
        mock_db.query().filter().first.return_value = None
        
        duplicate_status = is_duplicate("t3_abc123", mock_db)
        self.assertFalse(duplicate_status)
        
        # 2. Test when the post EXISTS in the database within 24h (duplicate)
        mock_db.query().filter().first.return_value = ScoutedSignal(
            original_post_id="t3_abc123",
            created_at=datetime.now(timezone.utc)
        )
        
        duplicate_status = is_duplicate("t3_abc123", mock_db)
        self.assertTrue(duplicate_status)

if __name__ == '__main__':
    unittest.main()
