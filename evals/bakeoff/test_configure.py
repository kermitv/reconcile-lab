import os
import unittest

import run


class ConfigureEndpoint(unittest.TestCase):
    def tearDown(self):
        os.environ.pop("MLX_API_KEY", None)
        os.environ.pop("XAI_API_KEY", None)
        os.environ["MLX_MODEL"] = "default_model"

    def test_local_snapshot_keeps_the_server_default(self):
        os.environ["XAI_API_KEY"] = "secret"
        os.environ["MLX_API_KEY"] = "secret"
        self.assertIsNone(run.configure("/tmp/snapshot"))
        self.assertEqual(os.environ["MLX_MODEL"], "default_model")
        self.assertNotIn("MLX_API_KEY", os.environ)
        self.assertFalse(run.is_remote("/tmp/snapshot"))

    def test_remote_entry_uses_its_model_and_named_key(self):
        os.environ["XAI_API_KEY"] = "secret"
        entry = {
            "url": "https://api.x.ai/v1/chat/completions",
            "api_key_env": "XAI_API_KEY",
            "model": "grok-4.7",
        }
        self.assertIsNone(run.configure(entry))
        self.assertEqual(os.environ["MLX_MODEL"], "grok-4.7")
        self.assertEqual(os.environ["MLX_URL"], entry["url"])
        self.assertEqual(os.environ["MLX_API_KEY"], "secret")
        self.assertTrue(run.is_remote(entry))

    def test_missing_key_is_reported_without_calling(self):
        entry = {"url": "https://api.x.ai/v1/chat/completions", "api_key_env": "XAI_API_KEY", "model": "grok-4.7"}
        self.assertEqual(run.configure(entry), "Set XAI_API_KEY in the environment.")


if __name__ == "__main__":
    unittest.main()
