import json
import urllib.request

OLLAMA_URL = "http://127.0.0.1:11434"
# A proxy or redirect must not send study text away from the local Ollama service.


class LocalOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class LocalAIError(Exception):
    pass


def request(path, body=None, timeout=5):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), LocalOnly())
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(OLLAMA_URL + path, data=data, headers={"Content-Type": "application/json"})
    try:
        with opener.open(req, timeout=timeout) as response:
            return json.load(response)
    except (OSError, ValueError) as error:
        raise LocalAIError("Could not reach local Ollama. Open Ollama, check the selected model, and try again.") from error


def models():
    return [
        item["name"] for item in request("/api/tags").get("models", [])
        if item.get("name") and not item.get("remote_model") and not item.get("remote_host")
        and not item["name"].split(":")[-1].endswith("cloud")
    ]


def generate(model, system, prompt, timeout):
    if model not in models():
        raise LocalAIError("Choose a downloaded local Ollama model in Edit set. Cloud models are excluded.")
    data = request("/api/chat", {
        "model": model, "stream": False, "format": "json",
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
    }, timeout=timeout)
    content = data.get("message", {}).get("content")
    if not isinstance(content, str) or not content.strip():
        raise LocalAIError("The Ollama model returned no answer. Try again or select another model.")
    return content
