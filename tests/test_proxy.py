import unittest
import threading
import time
from proxygmn.config import load_config, save_config
from proxygmn.proxy import KeyManager

class TestProxyGmn(unittest.TestCase):
    def setUp(self):
        # Backup config or use test keys
        self.original_config = load_config()

    def tearDown(self):
        save_config(self.original_config)

    def test_key_manager_rotation(self):
        test_config = {
            "provider": "google_ai_studio",
            "port": 8787,
            "delay_seconds": 0.0,
            "keys": [
                {"id": "key1", "label": "One", "api_key": "AIzaKey1", "enabled": True},
                {"id": "key2", "label": "Two", "api_key": "AIzaKey2", "enabled": True}
            ]
        }
        save_config(test_config)
        
        km = KeyManager()
        k1 = km.get_next_key()
        k2 = km.get_next_key()
        k3 = km.get_next_key()

        self.assertIsNotNone(k1)
        self.assertIsNotNone(k2)
        self.assertEqual(k1["id"], "key1")
        self.assertEqual(k2["id"], "key2")
        self.assertEqual(k3["id"], "key1") # Wrapped around round-robin

    def test_key_manager_fallback_and_cooldown(self):
        test_config = {
            "provider": "google_ai_studio",
            "port": 8787,
            "delay_seconds": 0.0,
            "keys": [
                {"id": "key1", "label": "One", "api_key": "AIzaKey1", "enabled": True},
                {"id": "key2", "label": "Two", "api_key": "AIzaKey2", "enabled": True}
            ]
        }
        save_config(test_config)

        km = KeyManager()
        # Report failure on key1 (429)
        km.report_failure("key1", 429)

        # Next key should be key2 because key1 is in cooldown
        k = km.get_next_key()
        self.assertEqual(k["id"], "key2")

        # Request again immediately, should still be key2 because key1 is in cooldown
        k_again = km.get_next_key()
        self.assertEqual(k_again["id"], "key2")

if __name__ == "__main__":
    unittest.main()
