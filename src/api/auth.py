"""Staff authentication: verify a bearer JWT issued by an external identity provider. This module never issues tokens.

Claim contract (documented in ADR-007; the identity provider is a founder decision, not made yet):
  iss, aud   must equal configured values            exp, iat   required; lifetime (exp - iat) <= 12 h
  sub        the staff user's UUID (matches mda.users.id)
  amr        list of authentication methods; MFA is recognised only if it contains "mfa"
  kid        header must name a key in the configured JWKS
Algorithms are an allowlist of asymmetric ones (RS256, ES256): 'none' and shared-secret algorithms are refused outright, which closes
algorithm-confusion attacks. Revocation: the database compares `iat` with the user's revocation watermark and checks membership on every statement."""
import dataclasses, datetime as dt, json, threading, time, uuid
import jwt
from jwt import PyJWK

ALGORITHMS = ("RS256", "ES256")
KEY_TYPE = {"RS256": "RSA", "ES256": "EC"}
MAX_LIFETIME_SECONDS = 12 * 3600
LEEWAY_SECONDS = 30


class AuthError(Exception):
    """Raised for any token problem. `reason` is a short machine code for logs; callers return a generic 401 to the client."""
    def __init__(self, reason: str): super().__init__(reason); self.reason = reason


@dataclasses.dataclass(frozen=True)
class Principal:
    user_id: uuid.UUID
    mfa: bool
    issued_at: dt.datetime
    expires_at: dt.datetime


class StaticJwks:
    def __init__(self, jwks: dict):
        keys = jwks.get("keys") if isinstance(jwks, dict) else None
        if not isinstance(keys, list) or not keys: raise AuthError("jwks_empty")
        self._keys = {}
        for k in keys:
            if not isinstance(k, dict) or "kid" not in k: raise AuthError("jwks_key_without_kid")
            if k.get("kty") not in ("RSA", "EC"): continue
            if "d" in k or "p" in k or "q" in k: raise AuthError("jwks_contains_private_key")      # a private key in the JWKS is a configuration disaster
            self._keys[k["kid"]] = PyJWK.from_dict(k)
        if not self._keys: raise AuthError("jwks_no_usable_keys")

    @classmethod
    def from_file(cls, path):
        with open(path, "r", encoding="utf-8") as f: return cls(json.load(f))

    def key_for(self, kid: str):
        k = self._keys.get(kid)
        if k is None: raise AuthError("unknown_kid")
        return k


class HttpJwks:
    """JWKS fetched over HTTPS and cached. Unknown kid triggers at most one refetch per `min_refresh` seconds. Fetch failure fails closed."""
    def __init__(self, url: str, client, ttl: int = 300, min_refresh: int = 30, clock=time.monotonic):
        if not url.startswith("https://"): raise AuthError("jwks_url_not_https")
        self.url, self.client, self.ttl, self.min_refresh, self.clock = url, client, ttl, min_refresh, clock
        self._set, self._at, self._lock = None, -1e9, threading.Lock()

    def _refresh(self):
        try:
            r = self.client.get(self.url, timeout=5.0)
            r.raise_for_status()
            self._set = StaticJwks(r.json())
            self._at = self.clock()
        except AuthError: raise
        except Exception: raise AuthError("jwks_fetch_failed")

    def key_for(self, kid: str):
        with self._lock:
            age = self.clock() - self._at
            if self._set is None or age > self.ttl: self._refresh()
            try: return self._set.key_for(kid)
            except AuthError as e:
                if e.reason != "unknown_kid" or self.clock() - self._at < self.min_refresh: raise
                self._refresh()
                return self._set.key_for(kid)


class TokenVerifier:
    def __init__(self, jwks, issuer: str, audience: str, clock=lambda: dt.datetime.now(dt.timezone.utc)):
        if not issuer or not audience: raise AuthError("issuer_and_audience_required")
        self.jwks, self.issuer, self.audience, self.clock = jwks, issuer, audience, clock

    def verify(self, token: str) -> Principal:
        if not isinstance(token, str) or not token or len(token) > 8192: raise AuthError("malformed")
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError:
            raise AuthError("malformed")
        if header.get("alg") not in ALGORITHMS: raise AuthError("alg_not_allowed")
        kid = header.get("kid")
        if not isinstance(kid, str) or not kid: raise AuthError("kid_missing")
        jwk = self.jwks.key_for(kid)
        if KEY_TYPE[header["alg"]] != jwk.key_type: raise AuthError("key_type_mismatch")       # e.g. an ES256 token naming an RSA key
        try:
            claims = jwt.decode(token, key=jwk.key, algorithms=list(ALGORITHMS), audience=self.audience, issuer=self.issuer, leeway=LEEWAY_SECONDS,
                                options={"require": ["exp", "iat", "iss", "aud", "sub"], "verify_signature": True, "verify_exp": True, "verify_iat": True,
                                         "verify_aud": True, "verify_iss": True})
        except jwt.ExpiredSignatureError: raise AuthError("expired")
        except jwt.InvalidAudienceError: raise AuthError("bad_audience")
        except jwt.InvalidIssuerError: raise AuthError("bad_issuer")
        except jwt.PyJWTError as e: raise AuthError("invalid:" + type(e).__name__)
        except (TypeError, ValueError): raise AuthError("invalid_key")
        iat, exp = claims["iat"], claims["exp"]
        if not isinstance(iat, (int, float)) or not isinstance(exp, (int, float)) or isinstance(iat, bool) or isinstance(exp, bool): raise AuthError("bad_time_claims")
        if exp - iat > MAX_LIFETIME_SECONDS or exp <= iat: raise AuthError("lifetime_not_allowed")
        if not isinstance(claims["sub"], str): raise AuthError("sub_not_uuid")
        try: user_id = uuid.UUID(claims["sub"])
        except ValueError: raise AuthError("sub_not_uuid")
        if str(user_id) != claims["sub"]: raise AuthError("sub_not_canonical_uuid")             # lower-case hyphenated form only: one spelling per user
        amr = claims.get("amr", [])
        mfa = isinstance(amr, list) and "mfa" in amr
        return Principal(user_id, mfa, dt.datetime.fromtimestamp(iat, dt.timezone.utc), dt.datetime.fromtimestamp(exp, dt.timezone.utc))
