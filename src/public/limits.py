"""Per-IP rate limits for the public site, kept in memory (one instance; nothing about a visitor is stored). Token buckets, bounded in size so a
flood of distinct addresses cannot exhaust memory."""
import collections, threading, time


class Buckets:
    def __init__(self, capacity: float, per_second: float, max_keys: int = 20_000, clock=time.monotonic):
        self.capacity, self.rate, self.max_keys, self.clock = float(capacity), float(per_second), max_keys, clock
        self._b: collections.OrderedDict[str, tuple[float, float]] = collections.OrderedDict()
        self._lock = threading.Lock()

    def take(self, key: str, cost: float = 1.0) -> tuple[bool, int]:
        """(allowed, seconds to wait before retrying)."""
        now = self.clock()
        with self._lock:
            tokens, last = self._b.pop(key, (self.capacity, now))
            tokens = min(self.capacity, tokens + (now - last) * self.rate)
            ok = tokens >= cost
            if ok: tokens -= cost
            self._b[key] = (tokens, now)
            while len(self._b) > self.max_keys: self._b.popitem(last=False)      # forget the longest-idle address first
            wait = 0 if ok else max(1, int((cost - tokens) / self.rate) + 1)
            return ok, wait


def client_ip(scope, trust_proxy: bool) -> str:
    """The socket's peer address; behind a trusted proxy (Render) the LAST X-Forwarded-For entry, which that proxy appended. Entries a visitor
    sends themselves come before it, so they cannot choose their own bucket."""
    if trust_proxy:
        for k, v in scope.get("headers") or []:
            if k == b"x-forwarded-for":
                last = v.decode("latin-1").split(",")[-1].strip()
                if last and len(last) <= 45 and all(ch in "0123456789abcdefABCDEF.:" for ch in last): return last
    client = scope.get("client")
    return client[0] if client else "unknown"
