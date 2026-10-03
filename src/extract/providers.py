"""Provider-agnostic LLM layer. Pick provider/model in config.yaml or env; code elsewhere never changes.
API keys come from environment variables only (GEMINI_API_KEY, GROQ_API_KEY, OPENAI_API_KEY). Never hard-code or commit keys."""
import os, json, base64, httpx

class Provider:
    name = "base"
    def extract(self, system: str, text: str | None, image: bytes | None = None, mime: str | None = None) -> str:
        raise NotImplementedError

class Gemini(Provider):
    name = "gemini"
    def __init__(self, model="gemini-2.5-flash"): self.model = model; self.key = os.environ["GEMINI_API_KEY"]
    def extract(self, system, text, image=None, mime=None):
        parts = []
        if text: parts.append({"text": text})
        if image: parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(image).decode()}})
        r = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            headers={"x-goog-api-key": self.key},
            json={"system_instruction": {"parts": [{"text": system}]}, "contents": [{"parts": parts}],
                  "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}, timeout=60)
        r.raise_for_status(); return r.json()["candidates"][0]["content"]["parts"][0]["text"]

class OpenAICompat(Provider):
    """Works for OpenAI and Groq (OpenAI-compatible chat completions). Text only here."""
    def __init__(self, base_url, key_env, model, name):
        self.base, self.model, self.name, self.key = base_url, model, name, os.environ[key_env]
    def extract(self, system, text, image=None, mime=None):
        r = httpx.post(f"{self.base}/chat/completions", headers={"Authorization": f"Bearer {self.key}"},
            json={"model": self.model, "temperature": 0, "response_format": {"type": "json_object"},
                  "messages": [{"role": "system", "content": system}, {"role": "user", "content": text or ""}]}, timeout=60)
        r.raise_for_status(); return r.json()["choices"][0]["message"]["content"]

class RegexBaseline(Provider):
    """NOT an LLM. Deterministic parser for the clean synthetic text files. Used to test the eval harness offline
    and as the floor any real model must beat on messy input. Its score on clean text says nothing about LLM accuracy."""
    name = "regex_baseline"
    def extract(self, system, text, image=None, mime=None):
        import re
        t = text or ""; out = {}
        first = t.splitlines()[1].lower().replace(" ", "_") if len(t.splitlines()) > 1 else ""
        out["doc_type"] = first or None
        m = re.search(r"Date: (\d{4}-\d{2}-\d{2})", t); out["date"] = m.group(1) if m else None
        m = re.search(r"Total GBP: ([\d.]+)", t); out["total"] = float(m.group(1)) if m else None
        m = re.search(r"(?:Customer|Supplier): (.+)", t); out["counterparty"] = m.group(1).strip() if m else None
        out["vat_number_present"] = "VAT number:" in t
        out["confidence"] = {k: (0.99 if out.get(k) is not None else 0.0) for k in ("doc_type", "date", "total", "counterparty")}
        return json.dumps(out)

def get_provider(name: str, model: str | None = None) -> Provider:
    if name == "gemini": return Gemini(model or "gemini-2.5-flash")
    if name == "groq": return OpenAICompat("https://api.groq.com/openai/v1", "GROQ_API_KEY", model or "llama-3.3-70b-versatile", "groq")
    if name == "openai": return OpenAICompat("https://api.openai.com/v1", "OPENAI_API_KEY", model or "gpt-4o-mini", "openai")
    if name == "regex_baseline": return RegexBaseline()
    raise ValueError(name)
