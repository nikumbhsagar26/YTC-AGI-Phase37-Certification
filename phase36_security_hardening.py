"""Phase36 hardened staging/manifest controls. Candidate-only, no live paths."""
from __future__ import annotations
import hashlib,json,os,stat
from pathlib import Path
from typing import Any
import ytc_migration_engine_v0_2 as migration
from phase35_migration_validation import Phase35Error,canonical_bytes,sha256_bytes

_ALLOWED={"ytc_memory_v2.json","ytc_knowledge_v2.json","phase35_staging_manifest.json"}
def _reject_symlink(path:Path):
    if path.is_symlink(): raise Phase35Error(f"Symlink path component refused: {path}")
def _safe_root(root: str|Path)->Path:
    raw=Path(root).absolute()
    # Reject symlinks on every existing component before resolving.
    cur=Path(raw.anchor)
    for part in raw.parts[1:]:
        cur=cur/part
        if cur.exists() or cur.is_symlink(): _reject_symlink(cur)
    raw.mkdir(parents=True,exist_ok=True)
    resolved=raw.resolve(strict=True)
    if not resolved.is_dir():raise Phase35Error("Trusted staging root must be a directory")
    return resolved

def _stage_preview_secure_unclaimed(preview:dict[str,Any], trusted_root:str|Path, stage_name:str,
                                    *, fault_at:str|None=None)->dict[str,Any]:
    if not isinstance(stage_name,str) or not stage_name or stage_name in (".","..") or "/" in stage_name or "\\" in stage_name:
        raise Phase35Error("Stage name must be a single safe path component")
    if not isinstance(preview,dict) or not preview.get("report",{}).get("preview_only"):
        raise Phase35Error("Preview provenance marker missing")
    root=_safe_root(Path(trusted_root))
    dest=root/stage_name
    if dest.exists() or dest.is_symlink():raise Phase35Error("Staging directory already exists")
    dest.mkdir(mode=0o700)
    created=[]
    try:
        mem=preview["memory"];know=preview["knowledge"]
        migration.validate_v2_memory(mem);migration.validate_v2_knowledge(know)
        payloads={"ytc_memory_v2.json":canonical_bytes(mem)+b"\n",
                  "ytc_knowledge_v2.json":canonical_bytes(know)+b"\n"}
        for name,data in payloads.items():
            if name not in _ALLOWED:raise Phase35Error("Output name not allowlisted")
            if fault_at==name:raise OSError("Injected failure")
            target=dest/name
            flags=os.O_WRONLY|os.O_CREAT|os.O_EXCL
            if hasattr(os,"O_NOFOLLOW"):flags|=os.O_NOFOLLOW
            fd=os.open(target,flags,0o600)
            created.append(target)
            with os.fdopen(fd,"wb") as f:
                f.write(data);f.flush();os.fsync(f.fileno())
        for name,obj in (("ytc_memory_v2.json",mem),("ytc_knowledge_v2.json",know)):
            read=json.loads((dest/name).read_text(encoding="utf-8"))
            if read!=obj:raise Phase35Error("Read-back payload mismatch")
        manifest={"phase":36,"artifact_state":"security_validated_candidate_staging",
          "schema_version":2,"files":{name:sha256_bytes(data) for name,data in payloads.items()},
          "file_names":sorted(payloads),"live_core_integration":False}
        mp=dest/"phase35_staging_manifest.json"
        fd=os.open(mp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);created.append(mp)
        with os.fdopen(fd,"wb") as f:
            f.write(canonical_bytes(manifest)+b"\n");f.flush();os.fsync(f.fileno())
        # Restrict candidate directory permissions (best effort, POSIX semantics).
        try:os.chmod(dest,0o700)
        except OSError:pass
        return manifest
    except Exception:
        for f in reversed(created):
            try:f.unlink()
            except OSError:pass
        try:dest.rmdir()
        except OSError:pass
        raise


def stage_preview_secure(preview:dict[str,Any], trusted_root:str|Path, stage_name:str,
                        *, fault_at:str|None=None)->dict[str,Any]:
    """Public crash-recoverable staging API; preserves the Phase 36 call signature."""
    # Lazy import avoids a module cycle: Phase 37 recovery uses the private
    # Phase 36 primitive only after it has created a durable ownership claim.
    from phase37_crash_recovery import stage_preview_recoverable
    return stage_preview_recoverable(preview, trusted_root, stage_name, fault_at=fault_at)


def _reject_symlink_components(path:Path):
    absolute=path.absolute()
    current=Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current=current/part
        if current.exists() or current.is_symlink():
            _reject_symlink(current)

def verify_stage_manifest(stage_dir:str|Path)->dict[str,Any]:
    d=Path(stage_dir).absolute()
    _reject_symlink_components(d)
    _reject_symlink(d)
    if not d.is_dir():raise Phase35Error("Staging folder missing or not a directory")
    manifest_path=d/"phase35_staging_manifest.json"
    _reject_symlink(manifest_path)
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    names=manifest.get("file_names")
    if not isinstance(names,list) or sorted(names)!=["ytc_knowledge_v2.json","ytc_memory_v2.json"]:
        raise Phase35Error("Manifest file allowlist mismatch")
    hashes=manifest.get("files")
    if not isinstance(hashes,dict) or set(hashes)!=set(names):raise Phase35Error("Manifest hash keys mismatch")
    for name in names:
        if name not in _ALLOWED:raise Phase35Error("Manifest contains unsafe path")
        target=d/name;_reject_symlink(target)
        if not target.is_file():raise Phase35Error("Manifest payload missing")
        actual=sha256_bytes(target.read_bytes())
        if not isinstance(hashes[name],str) or actual!=hashes[name]:
            raise Phase35Error("Manifest payload hash mismatch")
    # Refuse unexpected files; protects against untracked additions in the package.
    actual_names={p.name for p in d.iterdir()}
    if actual_names!=set(names)|{"phase35_staging_manifest.json"}:
        raise Phase35Error("Unexpected staging artifacts")
    return manifest
