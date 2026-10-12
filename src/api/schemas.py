"""Request bodies. Strict: unknown fields are rejected, text is trimmed, control characters and oversized values are refused before any SQL runs."""
import datetime as dt, re, unicodedata, uuid
from typing import Literal
from pydantic import BaseModel, ConfigDict, field_validator, model_validator

_EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,189}\.[^@\s]{2,}$")


def clean_text(v: str, field: str, max_len: int) -> str:
    v = v.strip()
    if not v: raise ValueError(f"{field} must not be empty")
    if len(v) > max_len: raise ValueError(f"{field} is longer than {max_len} characters")
    if any(unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp") for c in v): raise ValueError(f"{field} contains control or invisible formatting characters")
    return v


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ClientCreate(_Strict):
    name: str
    reference: str | None = None
    contact_email: str | None = None

    @field_validator("name")
    @classmethod
    def _n(cls, v): return clean_text(v, "name", 200)

    @field_validator("reference")
    @classmethod
    def _r(cls, v): return None if v is None else clean_text(v, "reference", 50)

    @field_validator("contact_email")
    @classmethod
    def _e(cls, v):
        if v is None: return None
        v = clean_text(v, "contact_email", 254)
        if not _EMAIL.match(v): raise ValueError("contact_email is not a valid address")
        return v


class ClientPatch(ClientCreate):
    name: str | None = None

    @model_validator(mode="after")
    def _nonempty(self):
        if not self.model_fields_set: raise ValueError("no fields to update")
        if "name" in self.model_fields_set and self.name is None: raise ValueError("name cannot be null")
        return self

    @field_validator("name")
    @classmethod
    def _n(cls, v): return None if v is None else clean_text(v, "name", 200)


class JobCreate(_Strict):
    client_id: uuid.UUID
    title: str
    period_start: dt.date
    period_end: dt.date
    status: Literal["draft", "open", "closed"] = "draft"

    @field_validator("title")
    @classmethod
    def _t(cls, v): return clean_text(v, "title", 200)

    @model_validator(mode="after")
    def _p(self):
        if self.period_end < self.period_start: raise ValueError("period_end is before period_start")
        return self


class JobPatch(_Strict):
    title: str | None = None
    period_start: dt.date | None = None
    period_end: dt.date | None = None
    status: Literal["draft", "open", "closed"] | None = None

    @field_validator("title")
    @classmethod
    def _t(cls, v): return None if v is None else clean_text(v, "title", 200)

    @model_validator(mode="after")
    def _p(self):
        if not self.model_fields_set: raise ValueError("no fields to update")
        for f in self.model_fields_set:
            if getattr(self, f) is None: raise ValueError(f"{f} cannot be null")
        if self.period_start and self.period_end and self.period_end < self.period_start: raise ValueError("period_end is before period_start")
        return self


class LinkCreate(_Strict):
    expires_in_days: int = 14                   # founder decision: 14 by default, at most 30
    max_files: int | None = None                # default: the job's remaining capacity (at most 20)
    access_code: bool = False                   # optional code sent separately; 5 wrong tries lock the link

    @field_validator("expires_in_days")
    @classmethod
    def _d(cls, v):
        if not 1 <= v <= 30: raise ValueError("expires_in_days must be between 1 and 30")
        return v

    @field_validator("max_files")
    @classmethod
    def _m(cls, v):
        if v is not None and not 1 <= v <= 20: raise ValueError("max_files must be between 1 and 20")
        return v
