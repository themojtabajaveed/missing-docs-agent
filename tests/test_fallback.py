import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src" / "extract"))
from providers import FallbackChain, Provider, RegexBaseline

class Boom(Provider):
    name = "boom"; supports_images = True
    def extract(self, *a, **k): raise RuntimeError("429 RESOURCE_EXHAUSTED daily quota")
class Ok(Provider):
    name = "ok"; supports_images = False
    def extract(self, *a, **k): return json.dumps({"doc_type": "x"})
class Vision(Provider):
    name = "vision"; supports_images = True
    def extract(self, *a, **k): return json.dumps({"doc_type": "img"})

def test_failover_text():
    c = FallbackChain([Boom(), Ok()]); out = c.extract("s", "t")
    assert json.loads(out)["doc_type"] == "x" and c.last_used == "ok" and c.events[0]["failed"] == "boom"
def test_image_skips_text_only():
    c = FallbackChain([Ok(), Vision()]); assert json.loads(c.extract("s", None, b"x", "image/png"))["doc_type"] == "img"
    assert c.events[0]["skipped"] == "ok"
def test_two_gemini_then_text():
    c = FallbackChain([Boom(), Boom(), Ok()]); assert c.extract("s", "t") and c.last_used == "ok" and len(c.events) == 2
def test_all_fail():
    try: FallbackChain([Boom(), Boom()]).extract("s", "t")
    except RuntimeError: return
    raise AssertionError
if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok", n)
