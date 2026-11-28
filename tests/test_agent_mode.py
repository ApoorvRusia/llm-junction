"""Agent-mode tests: --json output, exit-code contract, schema conformance.

No network, no real keys. CLI runs go through junction.main() with patched
argv/stdout and a fake HTTP opener, exactly as an agent would drive it.

Run:  python3 -m unittest discover -s tests -v
"""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import junction  # noqa: E402
from test_providers import FakeOpener, completion  # noqa: E402

SCHEMAS_DIR = os.path.join(os.path.dirname(__file__), "..", "schemas")


def load_schema(name):
    with open(os.path.join(SCHEMAS_DIR, name)) as f:
        return json.load(f)


class AgentModeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        home = self.tmp.name
        patches = [
            mock.patch.object(junction, "PROVIDERS_PATH",
                              "/nonexistent/providers.json"),
            mock.patch.object(junction, "HOME", home),
            mock.patch.object(junction, "THREADS_DIR",
                              os.path.join(home, "threads")),
            mock.patch.object(junction, "CONFIG_PATH",
                              os.path.join(home, "config.json")),
            mock.patch.object(junction, "USAGE_PATH",
                              os.path.join(home, "usage.jsonl")),
            mock.patch.dict(os.environ, {"GROQ_API_KEY": "test-key",
                                         "OPENROUTER_API_KEY": ""}),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def run_cli(self, argv, opener=None):
        """Run junction.main() with argv; return (exit_code, stdout_text)."""
        out = io.StringIO()
        patches = [mock.patch.object(sys, "argv", ["junction"] + argv)]
        if opener is not None:
            patches.append(mock.patch("urllib.request.build_opener",
                                      return_value=opener))
        for p in patches:
            p.start()
        try:
            with contextlib.redirect_stdout(out):
                code = junction.main()
        finally:
            for p in patches:
                p.stop()
        return code, out.getvalue()

    def assert_schema_required(self, schema_name, obj):
        schema = load_schema(schema_name)
        for key in schema["required"]:
            self.assertIn(key, obj, f"{schema_name}: missing {key}")

    def test_providers_json(self):
        code, out = self.run_cli(["providers", "--json"])
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assert_schema_required("providers.schema.json", doc)
        self.assertEqual(len(doc["providers"]), 11)
        by_name = {p["name"]: p for p in doc["providers"]}
        self.assertEqual(by_name["ollama"]["key_state"], "not-needed")
        self.assertEqual(by_name["groq"]["key_state"], "set")
        self.assertEqual(by_name["xai"]["key_state"], "missing")

    def test_ask_json(self):
        opener = FakeOpener(completion(text="agent answer"))
        code, out = self.run_cli(
            ["ask", "groq::some-model", "hi", "--json"], opener=opener)
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assert_schema_required("ask-result.schema.json", doc)
        self.assertEqual(doc["text"], "agent answer")
        self.assertEqual(doc["provider"], "groq")
        self.assertEqual(doc["model_requested"], "groq::some-model")

    def test_ask_human_mode_unchanged(self):
        opener = FakeOpener(completion(text="human answer"))
        code, out = self.run_cli(["ask", "groq::some-model", "hi"],
                                 opener=opener)
        self.assertEqual(code, 0)
        self.assertIn("[via groq::mock-model]", out)
        self.assertIn("human answer", out)

    def test_keyless_json_error_exit_1(self):
        with mock.patch.object(junction, "VAULT_CONNECTIONS", {}):
            code, out = self.run_cli(["ask", "xai::grok-4", "hi", "--json"])
        self.assertEqual(code, 1)
        doc = json.loads(out)
        self.assert_schema_required("error.schema.json", doc)
        self.assertFalse(doc["ok"])
        self.assertIn("No API key for provider 'xai'", doc["error"])

    def test_keyless_human_error_goes_to_stderr(self):
        err = io.StringIO()
        with mock.patch.object(junction, "VAULT_CONNECTIONS", {}):
            with mock.patch.object(sys, "argv",
                                   ["junction", "ask", "xai::grok-4", "hi"]):
                with contextlib.redirect_stderr(err):
                    code = junction.main()
        self.assertEqual(code, 1)
        self.assertIn("junction: error: No API key", err.getvalue())

    def test_usage_error_exit_2(self):
        with mock.patch.object(sys, "argv", ["junction"]):
            with contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as ctx:
                    junction.main()
        self.assertEqual(ctx.exception.code, 2)

    def test_usage_json(self):
        code, out = self.run_cli(["usage", "--json"])
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assert_schema_required("usage.schema.json", doc)
        self.assertEqual(doc["cap"], 50)

    def test_roundtable_json(self):
        opener = FakeOpener(completion(text="rt answer"))
        code, out = self.run_cli(
            ["roundtable", "q?", "--models", "groq::m1,groq::m2", "--json"],
            opener=opener)
        self.assertEqual(code, 0)
        doc = json.loads(out)
        self.assert_schema_required("roundtable-result.schema.json", doc)
        self.assertTrue(doc["answers"]["groq::m1"]["ok"])
        self.assertEqual(doc["answers"]["groq::m2"]["text"], "rt answer")

    def test_schemas_are_valid_json(self):
        for name in os.listdir(SCHEMAS_DIR):
            schema = load_schema(name)
            self.assertIn("$schema", schema, name)
            self.assertEqual(schema["type"], "object", name)

    def test_tool_manifest_is_valid_and_consistent(self):
        path = os.path.join(os.path.dirname(__file__), "..",
                            "junction.tool.json")
        with open(path) as f:
            manifest = json.load(f)
        self.assertEqual(manifest["name"], "llm-junction")
        self.assertEqual(manifest["version"], junction.VERSION)
        self.assertEqual(set(manifest["exitCodes"]), {"0", "1", "2"})
        for cmd in manifest["commands"]:
            schema_ref = cmd.get("outputSchema")
            if schema_ref:
                self.assertTrue(
                    os.path.exists(os.path.join(
                        os.path.dirname(__file__), "..", schema_ref)),
                    schema_ref)


if __name__ == "__main__":
    unittest.main()
