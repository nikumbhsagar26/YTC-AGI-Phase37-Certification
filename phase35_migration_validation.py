"""
Phase 35: isolated, non-destructive migration validation and staging.
No writes to original source files. Staging outputs are created only under
an explicitly supplied candidate staging directory.
"""
from __future__ import annotations
import hashlib, json, os, tempfile
from pathlib import Path
from typing import Any
import ytc_migration_engine_v0_2 as migration

class Phase35Error(RuntimeError): pass

def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()

def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")

def build_preview(memory_path: str|Path, knowledge_path: str|Path) -> dict[str, Any]:
    mp, kp = Path(memory_path), Path(knowledge_path)
    if mp.resolve() == kp.resolve():
        raise Phase35Error("Memory and knowledge sources must be separate files")
    before = {"memory": sha256_bytes(mp.read_bytes()), "knowledge": sha256_bytes(kp.read_bytes())}
    preview = migration.preview_from_files(mp, kp, source_label="phase35_candidate")
    after = {"memory": sha256_bytes(mp.read_bytes()), "knowledge": sha256_bytes(kp.read_bytes())}
    if before != after:
        raise Phase35Error("Source changed while migration preview was built")
    preview["phase35_validation"] = {
        "source_hashes_before": before, "source_hashes_after": after,
        "source_unchanged": True, "target_schema_version": 2,
        "preview_only": True
    }
    return preview

def stage_preview(preview: dict[str,Any], staging_dir: str|Path,
                  *, fault_at: str|None=None) -> dict[str,Any]:
    """Write validated v2 files to isolated staging; never overwrite sources."""
    if not isinstance(preview,dict) or not preview.get("report",{}).get("preview_only"):
        raise Phase35Error("Only a valid preview object may be staged")
    dest=Path(staging_dir).resolve()
    if not dest.exists(): dest.mkdir(parents=True)
    if not dest.is_dir(): raise Phase35Error("Staging destination is not a directory")
    mem=preview["memory"]; know=preview["knowledge"]
    migration.validate_v2_memory(mem); migration.validate_v2_knowledge(know)
    outputs={"ytc_memory_v2.json":canonical_bytes(mem)+b"\n",
             "ytc_knowledge_v2.json":canonical_bytes(know)+b"\n"}
    written=[]
    try:
        for name,raw in outputs.items():
            if fault_at==name: raise OSError("Injected staging failure: "+name)
            target=dest/name
            if target.exists(): raise Phase35Error("Refusing to overwrite staged artifact: "+name)
            # Exclusive create prevents accidental replacement in this candidate.
            with open(target,"xb") as f:
                f.write(raw); f.flush(); os.fsync(f.fileno())
            written.append(target)
        # Read back and validate both before publishing a manifest.
        mem_back=json.loads((dest/"ytc_memory_v2.json").read_text(encoding="utf-8"))
        know_back=json.loads((dest/"ytc_knowledge_v2.json").read_text(encoding="utf-8"))
        migration.validate_v2_memory(mem_back); migration.validate_v2_knowledge(know_back)
        if mem_back != mem or know_back != know:
            raise Phase35Error("Staged read-back differs from preview")
        manifest={
            "phase":"35","artifact_state":"validated_staging_only",
            "target_schema_version":2,
            "memory_file":"ytc_memory_v2.json",
            "knowledge_file":"ytc_knowledge_v2.json",
            "sha256":{"memory":sha256_bytes(outputs["ytc_memory_v2.json"]),
                      "knowledge":sha256_bytes(outputs["ytc_knowledge_v2.json"])},
            "source_hashes":preview["phase35_validation"]["source_hashes_before"],
            "source_unchanged":True,
            "live_core_integration":False
        }
        mpath=dest/"phase35_staging_manifest.json"
        if mpath.exists(): raise Phase35Error("Refusing to overwrite staging manifest")
        with open(mpath,"xb") as f:
            f.write(canonical_bytes(manifest)+b"\n"); f.flush(); os.fsync(f.fileno())
        return manifest
    except Exception:
        # Remove only files this function created. Source data is never touched.
        for path in written:
            try: path.unlink()
            except OSError: pass
        try:
            m=(dest/"phase35_staging_manifest.json")
            if m.exists() and m.stat().st_size==0: m.unlink()
        except OSError: pass
        raise
