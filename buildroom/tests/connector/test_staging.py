"""Exercise staging in a separate module so the live defaults stay intact."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]


class StagingTests(unittest.TestCase):
    def test_staging(self):
        spec = importlib.util.spec_from_file_location("staging_server", ROOT / "connector/server.py")
        server = importlib.util.module_from_spec(spec)
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {
            "BUILDROOM_STAGING": "1", "BUILDROOM_PUBLIC_URL": "https://staging.example.org",
            "BUILDROOM_DATA_DIR": folder, "BUILDROOM_JOIN_CODE": "",
        }, clear=True):
            spec.loader.exec_module(server)
            os.environ["BUILDROOM_MEMBERS_JSON"] = json.dumps({"members": [{
                "key_sha256": server.key_hash("fixture"), "status": "active", "email": "test@example.org"}]})
            app = server.build_app(Path(folder)/"members.json", ROOT/"skills", ROOT/"rollout/releases/README.md", None)
            self.assertFalse(app.join.open_now())
            self.assertFalse(app.source.check("wrong")[0])
            os.environ["BUILDROOM_STAGING_TESTERS_JSON"] = json.dumps({"members": [
                {"key_sha256": server.key_hash("tester"), "status": "active", "email": "tester@example.org"},
                {"key_sha256": server.key_hash("fixture"), "status": "lapsed"}]})
            self.assertTrue(app.source.check("tester")[0])
            self.assertTrue(app.source.check("fixture")[0])
            self.assertIn(server.key_hash("tester"), app.source.key_hashes())
            with patch.object(server, "STAGING", False):
                self.assertFalse(app.source.check("tester")[0])
                self.assertTrue(app.source.check("fixture")[0])
            self.assertTrue(app.source.check("tester")[0])
            del os.environ["BUILDROOM_STAGING_TESTERS_JSON"]
            self.assertFalse(app.source.check("tester")[0])
            self.assertTrue(app.source.check("fixture")[0])
            def request(method, **params):
                code, response = app.handle("fixture", dict(jsonrpc="2.0", id=1, method=method, params=params))
                self.assertEqual(code, 200)
                return response["result"]
            info = request("initialize")
            self.assertEqual(info["serverInfo"]["name"], "buildroom-staging")
            self.assertNotIn("connector-cleanup.md", info["instructions"])
            self.assertIn("separate test folder", info["instructions"])
            self.assertEqual(len(request("tools/list")["tools"]), 9)
            def call(name, **args):
                return request("tools/call", name=name, arguments=args)["content"][0]["text"]
            self.assertIn("2.0 Staging", call("buildroom_status"))
            self.assertEqual(call("buildroom_list_sessions").count("\n- buildroom-"), 50)
            skill = call("buildroom_start_session", skill="buildroom-os")
            self.assertIn("staging.example.org/skydive", skill)
            self.assertNotIn("guide.aimomentumlabs.com", skill)
            self.assertNotIn("retire_local_copies.py`.", skill)
            self.assertNotIn("guide.aimomentumlabs.com", call("buildroom_whats_new"))


if __name__ == "__main__":
    unittest.main()
