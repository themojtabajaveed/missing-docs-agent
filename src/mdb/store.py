"""Private object storage behind a small interface. Keys are built HERE from (tenant_id, object_id) - callers never pass a path or key -
so a request cannot name another tenant's object. LocalObjectStore keeps files under one private directory (0700 dirs, 0600 files, no symlinks).
It is the development/pilot-rehearsal backend; a private cloud bucket implementing the same interface replaces it once hosting is decided (ADR-007).
NOTE: authorization is decided by the database row (RLS) BEFORE the store is touched; the store's own tenant check is a second, independent barrier."""
import os, pathlib, tempfile, uuid
from typing import Protocol


class StoreError(RuntimeError): pass
class ObjectNotFound(StoreError): pass


def object_key(tenant_id: uuid.UUID, object_id: uuid.UUID) -> str:
    if not isinstance(tenant_id, uuid.UUID) or not isinstance(object_id, uuid.UUID): raise StoreError("tenant_id and object_id must be UUIDs")
    return f"{tenant_id}/{object_id}"


class ObjectStore(Protocol):
    def put(self, tenant_id: uuid.UUID, object_id: uuid.UUID, data: bytes) -> str: ...
    def get(self, tenant_id: uuid.UUID, object_id: uuid.UUID) -> bytes: ...
    def delete(self, tenant_id: uuid.UUID, object_id: uuid.UUID) -> None: ...


class LocalObjectStore:
    def __init__(self, root):
        root = pathlib.Path(root)
        if root.is_symlink(): raise StoreError("object store root must not be a symlink")
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        os.chmod(root, 0o700)
        self.root = root.resolve()

    def _dir(self, tenant_id, object_id) -> pathlib.Path:
        object_key(tenant_id, object_id)                            # validates both are real UUID objects: no strings, no path fragments
        d = self.root / str(tenant_id)
        if d.is_symlink() or (d.exists() and d.resolve().parent != self.root):
            raise StoreError("tenant directory is not a plain directory inside the store")        # defence in depth
        return d

    def put(self, tenant_id, object_id, data: bytes) -> str:
        if not isinstance(data, (bytes, bytearray)): raise StoreError("data must be bytes")
        d = self._dir(tenant_id, object_id)
        d.mkdir(mode=0o700, exist_ok=True)
        p = d / str(object_id)
        if p.exists() or p.is_symlink(): raise StoreError("object already exists; objects are write-once")
        fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp-")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data); f.flush(); os.fsync(f.fileno())
            os.chmod(tmp, 0o600)
            os.link(tmp, p)                                          # atomic create-if-absent (never overwrites)
        finally:
            try: os.unlink(tmp)
            except FileNotFoundError: pass
        return object_key(tenant_id, object_id)

    def get(self, tenant_id, object_id) -> bytes:
        p = self._dir(tenant_id, object_id) / str(object_id)
        if p.is_symlink() or not p.is_file(): raise ObjectNotFound(object_key(tenant_id, object_id))
        return p.read_bytes()

    def delete(self, tenant_id, object_id) -> None:
        p = self._dir(tenant_id, object_id) / str(object_id)
        try: p.unlink()
        except FileNotFoundError: pass
