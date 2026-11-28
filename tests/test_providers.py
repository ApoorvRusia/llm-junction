"""Mock-response tests for every registered switch in the switchboard.

No network, no real keys: each provider's request building (URL, auth
header, payload) and response parsing are verified against a fake opener
that returns a canned OpenAI-style completion. Providers ship registered
keyless, so the missing-key path is tested too.

Run:  python3 -m unittest discover -s tests -v
"""

import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import junction  # noqa: E402

EXPECTED = {
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "google-aistudio": (
        "https://generativelanguage.googleapis.com/v1beta/openai",
        "GOOGLE_AISTUDIO_API_KEY",
    ),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "cerebras": ("https://api.cerebras.ai/v1", "CEREBRAS_API_KEY"),
    "mistral": ("https://api.mistral.ai/v1", "MISTRAL_API_KEY"),
    "deepseek": ("https://api.deepseek.com/v1", "DEEPSEEK_API_KEY"),
    "xai": ("https://api.x.ai/v1", "XAI_API_KEY"),
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY"),
    "together": ("https://api.together.xyz/v1", "TOGETHER_API_KEY"),
    "sambanova": ("https://api.sambanova.ai/v1", "SAMBANOVA_API_KEY"),
    "ollama": ("http://localhost:11434/v1", "OLLAMA_API_KEY"),
}

KEYED = [name for name in EXPECTED if name != "ollama"]


def completion(text="hello from the mock", model="mock-model", reasoning=None):
    message = {"role": "assistant", "content": text}
    if reasoning is not None:
        message["reasoning"] = reasoning
    return {"model": model, "choices": [{"message": message}]}


class FakeResponse:
    def __init__(self, payload: dict):
        self._data = json.dumps(payload).encode("utf-8")
        self._sent = False

    def read(self, _n=-1):
        if self._sent:
            return b""
        self._sent = True
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return False


class FakeOpener:
    def __init__(self, payload: dict):
        self.payload = payload
        self.request = None

    def open(self, req, timeout=None):
        self.request = req
        return FakeResponse(self.payload)


class ProviderRegistryTests(unittest.TestCase):
    def setUp(self):
        # Force the built-in defaults (ignore any local providers.json).
        path_patch = mock.patch.object(
            junction, "PROVIDERS_PATH", "/nonexistent/providers.json")
        path_patch.start()
        self.addCleanup(path_patch.stop)
        # Start from a keyless environment for every provider.
        blank = {key_env: "" for _, key_env in EXPECTED.values()}
        env_patch = mock.patch.dict(os.environ, blank)
        env_patch.start()
        self.addCleanup(env_patch.stop)

    def post(self, prov_name, payload=None, model_id="some-model"):
        """Call _post_chat against a fake opener; return (opener, used, text)."""
        opener = FakeOpener(payload or completion())
        prov = junction._providers()["providers"][prov_name]
        with mock.patch("urllib.request.build_opener", return_value=opener):
            used, text = junction._post_chat(
                prov_name, prov, model_id,
                [{"role": "user", "content": "hi"}], max_tokens=16)
        return opener, used, text

    def test_defaults_register_all_eleven_switches(self):
        providers = junction._default_providers()["providers"]
        self.assertEqual(set(providers), set(EXPECTED))
        for name, (base_url, key_env) in EXPECTED.items():
            self.assertEqual(providers[name]["base_url"], base_url, name)
            self.assertEqual(providers[name]["key_env"], key_env, name)

    def test_ollama_is_the_only_no_auth_switch(self):
        providers = junction._default_providers()["providers"]
        no_auth = [n for n, p in providers.items() if p.get("auth") == "none"]
        self.assertEqual(no_auth, ["ollama"])
        self.assertNotIn("ollama", junction.VAULT_CONNECTIONS)
        for name in KEYED:
            self.assertEqual(junction.VAULT_CONNECTIONS[name], f"custom.{name}")

    def test_resolve_each_provider(self):
        for name, (base_url, _key_env) in EXPECTED.items():
            prov_name, prov, model_id = junction._resolve(f"{name}::m1")
            self.assertEqual(prov_name, name)
            self.assertEqual(prov["base_url"], base_url)
            self.assertEqual(model_id, "m1")

    def test_bare_model_id_uses_openrouter(self):
        prov_name, _prov, model_id = junction._resolve("google/gemma-3-27b-it:free")
        self.assertEqual(prov_name, "openrouter")
        self.assertEqual(model_id, "google/gemma-3-27b-it:free")

    def test_unknown_provider_names_the_known_ones(self):
        with self.assertRaises(RuntimeError) as ctx:
            junction._resolve("nosuch::m1")
        self.assertIn("unknown provider 'nosuch'", str(ctx.exception))
        self.assertIn("groq", str(ctx.exception))

    def test_each_keyed_provider_builds_and_parses(self):
        for name in KEYED:
            base_url, key_env = EXPECTED[name]
            with self.subTest(provider=name):
                with mock.patch.dict(os.environ, {key_env: "test-key"}):
                    opener, used, text = self.post(name)
                req = opener.request
                self.assertEqual(req.full_url, base_url + "/chat/completions")
                self.assertEqual(req.headers.get("Authorization"),
                                 "Bearer test-key")
                body = json.loads(req.data.decode("utf-8"))
                self.assertEqual(body["model"], "some-model")
                self.assertEqual(body["messages"],
                                 [{"role": "user", "content": "hi"}])
                self.assertEqual(body["max_tokens"], 16)
                self.assertEqual(used, "mock-model")
                self.assertEqual(text, "hello from the mock")

    def test_ollama_needs_no_key(self):
        opener, _used, text = self.post("ollama")
        self.assertEqual(opener.request.full_url,
                         "http://localhost:11434/v1/chat/completions")
        self.assertNotIn("Authorization", opener.request.headers)
        self.assertEqual(text, "hello from the mock")

    def test_ollama_still_sends_key_if_set(self):
        with mock.patch.dict(os.environ, {"OLLAMA_API_KEY": "proxy-key"}):
            opener, _used, _text = self.post("ollama")
        self.assertEqual(opener.request.headers.get("Authorization"),
                         "Bearer proxy-key")

    def test_keyless_provider_fails_with_clear_message(self):
        # Simulate a machine with no Secure Vault connections at all:
        # every keyed switch must stop with the clear "No API key" error.
        with mock.patch.object(junction, "VAULT_CONNECTIONS", {}):
            for name in KEYED:
                with self.subTest(provider=name):
                    with self.assertRaises(RuntimeError) as ctx:
                        self.post(name)
                    self.assertIn(f"No API key for provider '{name}'",
                                  str(ctx.exception))

    def test_vault_surrogate_used_when_env_key_missing(self):
        # With a vault connection available, the surrogate path attaches
        # the credential instead of raising (stubbed; no real vault here).
        calls = []

        class StubCredentials:
            @staticmethod
            def add_surrogate_to_request(request, connection, allowed_hosts):
                calls.append((connection, list(allowed_hosts)))
                request.add_header("Authorization", "Bearer hsurr:stub")

        with mock.patch.dict(sys.modules,
                             {"dynamic_credentials": StubCredentials}):
            opener, _used, text = self.post("groq")
        self.assertEqual(calls, [("custom.groq", ["api.groq.com"])])
        self.assertEqual(opener.request.headers.get("Authorization"),
                         "Bearer hsurr:stub")
        self.assertEqual(text, "hello from the mock")

    def test_reasoning_only_response_is_surfaced_labeled(self):
        payload = completion(text="", reasoning="thinking out loud")
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
            _opener, _used, text = self.post("groq", payload=payload)
        self.assertIn("[model returned no final answer", text)
        self.assertIn("thinking out loud", text)

    def test_unexpected_response_shape_raises(self):
        with mock.patch.dict(os.environ, {"XAI_API_KEY": "test-key"}):
            with self.assertRaises(RuntimeError) as ctx:
                self.post("xai", payload={"nope": True})
        self.assertIn("unexpected completion response", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
