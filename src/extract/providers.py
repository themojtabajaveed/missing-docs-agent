"""Provider-agnostic LLM layer. Pick provider/model in config.yaml or env; code elsewhere never changes.
API keys come from environment variables only (GEMINI_API_KEY, GROQ_API_KEY, OPENAI_API_KEY). Never hard-code or commit keys."""
import os, json, base64, time, httpx

class ProviderError(RuntimeError):
    def __init__(self, status, msg): super().__init__(msg); self.status = status

class Provider:
    name = "base"
    def extract(self, system: str, text: str | None, image: bytes | None = None, mime: str | None = None) -> str:
        raise NotImplementedError

class Gemini(Provider):
    name = "gemini"
    BASE = "https://generativelanguage.googleapis.com/v1beta"
    PREFER = ["gemini-2.5-flash", "gemini-flash-latest", "gemini-2.5-flash-lite", "gemini-flash-lite-latest", "gemini-2.0-flash"]
    def __init__(self, model="gemini-2.5-flash", key_env="GEMINI_API_KEY", name="gemini"):
        self.model, self.name, self.key = model, name, os.environ[key_env]
        self._resolved = False
    def list_models(self):
        r = httpx.get(f"{self.BASE}/models", headers={"x-goog-api-key": self.key}, params={"pageSize": 200}, timeout=30)
        r.raise_for_status()
        return [m["name"].split("/", 1)[1] for m in r.json().get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]
    def _resolve(self):
        """Called once on a 404: switch to a model this key can actually call."""
        self._resolved = True
        avail = self.list_models()
        for m in self.PREFER:
            if m in avail: self.model = m; return True
        flash = [m for m in avail if "flash" in m and "preview" not in m and "image" not in m and "tts" not in m]
        if flash: self.model = flash[0]; return True
        return False
    def extract(self, system, text, image=None, mime=None):
        parts = []
        if text: parts.append({"text": text})
        if image: parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(image).decode()}})
        body = {"system_instruction": {"parts": [{"text": system}]}, "contents": [{"parts": parts}],
                "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}
        for attempt in range(2):
            r = httpx.post(f"{self.BASE}/models/{self.model}:generateContent", headers={"x-goog-api-key": self.key}, json=body, timeout=45)
            if r.status_code == 404 and not self._resolved and self._resolve(): continue   # one model re-resolve, then give up
            if r.status_code in (429, 503) and attempt == 0:
                time.sleep(3); continue   # one short retry only; the chain fails over to the next provider after that
            break
        if r.status_code >= 400:
            raise ProviderError(r.status_code, f"HTTP {r.status_code} model={self.model}: {r.text[:200]}")
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]

class OpenAICompat(Provider):
    """Works for OpenAI and Groq (OpenAI-compatible chat completions). Text only here."""
    def __init__(self, base_url, key_env, model, name):
        self.base, self.model, self.name, self.key = base_url, model, name, os.environ[key_env]
    def extract(self, system, text, image=None, mime=None):
        r = httpx.post(f"{self.base}/chat/completions", headers={"Authorization": f"Bearer {self.key}"},
            json={"model": self.model, "temperature": 0, "response_format": {"type": "json_object"},
                  "messages": [{"role": "system", "content": system}, {"role": "user", "content": text or ""}]}, timeout=60)
        if r.status_code >= 400: raise ProviderError(r.status_code, f"HTTP {r.status_code}: {r.text[:200]}")
        return r.json()["choices"][0]["message"]["content"]

def load_input(path):
    """Return (text, image_bytes, mime) for a document file. Images/PDFs go to the model as inline data."""
    import pathlib, mimetypes
    p = pathlib.Path(path); mime = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".pdf"): return None, p.read_bytes(), mime
    return p.read_text(), None, None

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
        m = re.search(r"Billed to: (.+)", t); out["addressed_to"] = m.group(1).strip() if m else None
        out["vat_number_present"] = "VAT number:" in t
        out["confidence"] = {k: (0.99 if out.get(k) is not None else 0.0) for k in ("doc_type", "date", "total", "counterparty")}
        return json.dumps(out)

def get_provider(name: str, model: str | None = None) -> Provider:
    if name == "gemini": return Gemini(model or "gemini-2.5-flash")
    if name == "gemini_backup": return Gemini(model or "gemini-2.5-flash", "GEMINI_API_KEY_BACKUP", "gemini_backup")  # second Google account = separate free quota
    if name == "groq": return OpenAICompat("https://api.groq.com/openai/v1", "GROQ_API_KEY", model or "openai/gpt-oss-120b", "groq")
    if name == "openai": return OpenAICompat("https://api.openai.com/v1", "OPENAI_API_KEY", model or "gpt-4o-mini", "openai")
    if name == "regex_baseline": return RegexBaseline()
    raise ValueError(name)

class FallbackChain(Provider):
    """Try providers in order; failures are logged in self.events. Providers that cannot read images are skipped.
    Circuit breaker: a provider that fails 2 times in a row is switched off - for 65s after rate limits (429/503, per-minute quota),
    for the rest of the run after 404/401/403 (bad model or key). A success resets the count. A 429 also costs at most one short retry inside the provider."""
    supports_images = True
    def __init__(self, providers, now=time.monotonic):
        self.providers, self.events, self.name = providers, [], "chain(" + ",".join(p.name for p in providers) + ")"
        self.last_used, self.now = None, now
        self.model = ",".join(getattr(x, "model", "?") for x in providers)
        self.fails, self.off_until = {}, {}
    def extract(self, system, text, image=None, mime=None):
        last = None
        for p in self.providers:
            if image is not None and not getattr(p, "supports_images", False):
                self.events.append(dict(skipped=p.name, reason="no image support")); continue
            if self.off_until.get(p.name, 0) > self.now():
                self.events.append(dict(skipped=p.name, reason="circuit open")); continue
            try:
                out = p.extract(system, text, image, mime); json.loads(out); self.last_used = p.name; self.fails[p.name] = 0; return out
            except Exception as e:
                last = e; self.events.append(dict(failed=p.name, error=f"{type(e).__name__}: {str(e)[:200]}"))
                self.fails[p.name] = self.fails.get(p.name, 0) + 1
                st = getattr(e, "status", None)
                if st in (404, 401, 403) and self.fails[p.name] >= 2: self.off_until[p.name] = float("inf")
                elif self.fails[p.name] >= 2: self.off_until[p.name] = self.now() + 65
        raise RuntimeError(f"all providers failed: {last}")

Gemini.supports_images = True
OpenAICompat.supports_images = False   # Groq text model; set True only for a vision-capable model
RegexBaseline.supports_images = False

def get_chain(spec: str) -> Provider:
    """spec like 'gemini,gemini_backup,groq' (order = priority)"""
    ps = []
    for item in spec.split(","):
        n, _, m = item.strip().partition(":"); ps.append(get_provider(n, m or None))
    return ps[0] if len(ps) == 1 else FallbackChain(ps)


if __name__ == "__main__":
    # Preflight: python src/extract/providers.py   (prints status only, never the keys)
    for env in ("GEMINI_API_KEY", "GEMINI_API_KEY_BACKUP"):
        if env not in os.environ: print(env, "NOT SET"); continue
        g = Gemini(key_env=env)
        try:
            ms = g.list_models(); print(env, "key ok;", len(ms), "models; flash:", [m for m in ms if "flash" in m][:8])
            print("  test call:", json.loads(g.extract("Return JSON {\"ok\": true}", "ping"))," using", g.model)
        except Exception as e: print(env, "FAILED:", str(e)[:300])
