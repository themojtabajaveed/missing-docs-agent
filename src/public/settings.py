"""Settings of the public DocsDue demo site (M10), read once from the environment. No value here is a secret except DATABASE_URL and
DOCSDUE_FORM_SECRET, which are never logged, rendered or returned. See .env.example and docs/DEPLOY_DEMO.md."""
import dataclasses, os, re, secrets

EMAIL = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?)+")


class NotPublicDemo(RuntimeError):
    """Raised when the public app is started without MDA_PUBLIC_DEMO=1."""


@dataclasses.dataclass(frozen=True)
class Settings:
    database_url: str | None = None          # the site's own Postgres (pilot requests only); None: the form is closed
    form_secret: bytes = b""                 # signs the form's time token; random per process when not set
    operator_name: str | None = None         # the privacy notice's controller; None: the form is closed
    contact_email: str | None = None         # the privacy notice's contact; None: the form is closed
    processors: str = "our web hosting and database providers, acting only on our instructions"
    trust_proxy: bool = False                # True on Render: the client IP is the LAST X-Forwarded-For entry (the one the proxy adds)
    maintenance: bool = False                # every page is the maintenance page, except /healthz
    pilot_form: bool = True                  # the pilot form's kill switch
    per_ip_pilot_per_hour: int = 5
    site_pilot_per_day: int = 50
    site_pilot_total: int = 2000
    pages_per_minute: int = 120
    pages_burst: int = 60
    max_body: int = 16 * 1024
    retention_days: int = 365

    @property
    def form_open(self) -> bool:
        return bool(self.pilot_form and self.database_url and self.operator_name and self.contact_email)

    @property
    def form_closed_reason(self) -> str | None:
        if not self.pilot_form: return "switched_off"
        if not (self.operator_name and self.contact_email): return "operator_not_set"
        if not self.database_url: return "no_database"
        return None


def _flag(env, name, default=False):
    v = (env.get(name) or "").strip().lower()
    return default if v == "" else v in ("1", "true", "yes", "on")


def from_env(env=os.environ) -> Settings:
    if (env.get("MDA_PUBLIC_DEMO") or "").strip() != "1":
        raise NotPublicDemo("the public demo site starts only with MDA_PUBLIC_DEMO=1 (it serves synthetic data and no staff API)")
    secret = (env.get("DOCSDUE_FORM_SECRET") or "").encode()
    contact = (env.get("DOCSDUE_CONTACT_EMAIL") or "").strip() or None
    if contact and not EMAIL.fullmatch(contact): contact = None              # an unusable contact address closes the form rather than showing it
    form = (env.get("DOCSDUE_PILOT_FORM") or "on").strip().lower() not in ("off", "0", "false", "no")
    return Settings(database_url=(env.get("DATABASE_URL") or "").strip() or None,
                    form_secret=secret if len(secret) >= 32 else secrets.token_bytes(32),
                    operator_name=(env.get("DOCSDUE_OPERATOR_NAME") or "").strip()[:120] or None, contact_email=contact,
                    processors=(env.get("DOCSDUE_PROCESSORS") or "").strip()[:300] or Settings.processors,
                    trust_proxy=_flag(env, "MDA_TRUST_PROXY"), maintenance=_flag(env, "MDA_MAINTENANCE"), pilot_form=form)
