"""Minimal Ollama HTTP client (standard library only)."""
import hashlib
import json
import urllib.request


class OllamaClient:
    def __init__(self, base_url: str, timeout: int = 1800):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _post(self, path: str, payload: dict) -> dict:
        req = urllib.request.Request(
            self.base_url + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def model_info(self, model: str) -> dict:
        """Digest and chat template of a model (template is checked for injected dates)."""
        show = self._post("/api/show", {"model": model})
        template = show.get("template", "")
        tags = json.loads(urllib.request.urlopen(self.base_url + "/api/tags",
                                                 timeout=60).read().decode("utf-8"))
        digest = next((m.get("digest", "") for m in tags.get("models", [])
                       if m.get("name") == model or m.get("model") == model), "")
        return {
            "digest": digest,
            "template": template,
            "template_sha256": hashlib.sha256(template.encode("utf-8")).hexdigest(),
        }

    def chat(self, model: str, messages: list[dict], options: dict) -> dict:
        return self._post("/api/chat", {
            "model": model, "messages": messages, "options": options, "stream": False,
        })
