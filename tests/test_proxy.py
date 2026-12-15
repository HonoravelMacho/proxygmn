import unittest
import threading
import time
from proxygmn.config import load_config, save_config
from proxygmn.proxy import KeyManager, extract_model_from_request, parse_tokens_from_response
from proxygmn.telemetry import telemetry

class TestProxyGmnV2(unittest.TestCase):
    def setUp(self):
        self.original_config = load_config()
        stats_path = telemetry.stats_file
        if stats_path.exists():
            try:
                stats_path.unlink()
            except Exception:
                pass
        telemetry.load()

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
        k1, _ = km.get_next_key()
        k2, _ = km.get_next_key()
        k3, _ = km.get_next_key()

        self.assertIsNotNone(k1)
        self.assertIsNotNone(k2)
        self.assertEqual(k1["id"], "key1")
        self.assertEqual(k2["id"], "key2")
        self.assertEqual(k3["id"], "key1")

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
        km.report_failure("key1", 429)
        km.report_failure("key1", 500) # Should not increment fallbacks_count

        metrics = km.get_metrics()
        self.assertEqual(metrics["fallbacks_count"], 1)

        k, _ = km.get_next_key()
        self.assertEqual(k["id"], "key2")

    def test_extract_model_from_request(self):
        path1 = "/v1beta/models/gemini-2.5-flash:generateContent"
        body1 = b'{"contents": []}'
        self.assertEqual(extract_model_from_request(path1, body1), "gemini-2.5-flash")

        path2 = "/v1beta/models/gemini-3.0-flash:streamGenerateContent"
        body2 = b'{"model": "models/gemini-3.0-flash"}'
        self.assertEqual(extract_model_from_request(path2, body2), "gemini-3.0-flash")

    def test_parse_tokens_from_response(self):
        json_resp = b'{"candidates": [], "usageMetadata": {"promptTokenCount": 15, "candidatesTokenCount": 30, "totalTokenCount": 45}}'
        p, c = parse_tokens_from_response(json_resp, is_sse=False)
        self.assertEqual(p, 15)
        self.assertEqual(c, 30)

        sse_resp = b'data: {"usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 20}}\n\ndata: [DONE]\n'
        p_sse, c_sse = parse_tokens_from_response(sse_resp, is_sse=True)
        self.assertEqual(p_sse, 10)
        self.assertEqual(c_sse, 20)

    def test_telemetry_recording(self):
        telemetry.record_request("test_kid", "gemini-2.5-flash", 200, 10, 20, 0.5)
        stats = telemetry.get_key_stats("test_kid")
        self.assertEqual(stats["rpd"], 1)
        self.assertEqual(stats["prompt_tokens"], 10)
        self.assertEqual(stats["candidates_tokens"], 20)
        self.assertEqual(stats["total_tokens"], 30)
        self.assertEqual(telemetry.get_current_rpm("test_kid"), 1)

    def test_telemetry_concurrency(self):
        def worker():
            for _ in range(50):
                telemetry.record_request("concurrent_kid", "gemini-2.5-flash", 200, 1, 1, 0.1)

        threads = [threading.Thread(target=worker) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        stats = telemetry.get_key_stats("concurrent_kid")
        self.assertEqual(stats["rpd"], 200)
        self.assertEqual(stats["total_tokens"], 400)

if __name__ == "__main__":
    unittest.main()
