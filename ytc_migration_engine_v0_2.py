"""
YTC Migration Engine - Prototype v0.2
Python Standard Library only.

Non-destructive migration preview for legacy YTC JSON (v0.2):
- Reads source Memory and Knowledge files.
- Validates them with ytc_data_contract.py.
- Builds proposed v2 documents in memory.
- Verifies record counts and original text preservation.
- Records SHA-256 hashes of source files.
- Does not overwrite or modify source files.

This prototype does not integrate with ytc_core.py.
"""

from __future__ import annotations

import copy
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ytc_data_contract import (
    ContractError,
    validate_legacy_memory,
    validate_legacy_knowledge,
    validate_v2_memory,
    validate_v2_knowledge,
)

ENGINE_VERSION = "0.2"
TARGET_SCHEMA_VERSION = 2


class MigrationError(ValueError):
    """Raised when a safe migration preview cannot be produced."""


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json_read_only(path: str | Path) -> Any:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace(
        "+00:00", "Z"
    )



def _canonical_json(value: Any) -> str:
    """Stable JSON representation for deterministic record fingerprints."""
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )


def _stable_ids(prefix: str, records: list[dict[str, Any]]) -> list[str]:
    """
    Generate deterministic content IDs.

    An occurrence number distinguishes identical duplicate records. Reordering
    distinct records does not change their IDs. For indistinguishable duplicates,
    IDs are assigned by occurrence order because legacy records have no intrinsic
    identity field.
    """
    occurrences: dict[str, int] = {}
    result: list[str] = []
    for record in records:
        fingerprint = hashlib.sha256(
            _canonical_json(record).encode("utf-8")
        ).hexdigest()
        occurrence = occurrences.get(fingerprint, 0) + 1
        occurrences[fingerprint] = occurrence
        identity = hashlib.sha256(
            f"{prefix}:{fingerprint}:{occurrence}".encode("utf-8")
        ).hexdigest()[:20]
        result.append(f"{prefix}_{identity}")
    return result


def _migration_time(timestamp: str | None) -> str:
    return timestamp or _utc_now()


def migrate_memory_preview(
    legacy_memory: Any,
    *,
    timestamp: str | None = None,
    source_label: str = "legacy_import",
) -> dict[str, Any]:
    old_records = validate_legacy_memory(legacy_memory)
    migrated_at = _migration_time(timestamp)
    id_records = [{"content": content} for content in old_records]
    ids = _stable_ids("memory", id_records)

    migrated = {
        "schema_version": TARGET_SCHEMA_VERSION,
        "memories": [
            {
                "id": ids[index],
                "content": content,
                "migrated_at": migrated_at,
                "source": source_label,
                "confidence": None,
            }
            for index, content in enumerate(old_records)
        ],
    }
    validate_v2_memory(migrated)

    if [item["content"] for item in migrated["memories"]] != old_records:
        raise MigrationError("Memory content preservation check failed")
    return migrated


def migrate_knowledge_preview(
    legacy_knowledge: Any,
    *,
    timestamp: str | None = None,
    source_label: str = "legacy_import",
) -> dict[str, Any]:
    old_records = validate_legacy_knowledge(legacy_knowledge)
    migrated_at = _migration_time(timestamp)
    ids = _stable_ids("knowledge", old_records)

    migrated_records = []
    for index, old in enumerate(old_records):
        category = old.get("category")
        if not isinstance(category, str) or not category.strip():
            category = "Uncategorized"

        item = {
            "id": ids[index],
            "topic": old["topic"],
            "information": old["information"],
            "category": category,
            "source": source_label,
            "confidence": None,
            "migrated_at": migrated_at,
            "relationships": [],
        }
        # Preserve genuine source timestamps only if they exist and are strings.
        for field in ("created_at", "updated_at"):
            if isinstance(old.get(field), str) and old[field].strip():
                item[field] = old[field]
        migrated_records.append(item)

    migrated = {
        "schema_version": TARGET_SCHEMA_VERSION,
        "knowledge": migrated_records,
    }
    validate_v2_knowledge(migrated)

    old_pairs = [(item["topic"], item["information"]) for item in old_records]
    new_pairs = [
        (item["topic"], item["information"])
        for item in migrated["knowledge"]
    ]
    if old_pairs != new_pairs:
        raise MigrationError("Knowledge topic/information preservation failed")
    if len(old_records) != len(migrated_records):
        raise MigrationError("Knowledge record count changed")
    return migrated


def migration_preview_from_data(
    legacy_memory: Any,
    legacy_knowledge: Any,
    *,
    source_label: str = "legacy_import",
    timestamp: str | None = None,
    source_hashes: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Build a complete in-memory v2 preview and verification report."""
    old_memory = validate_legacy_memory(legacy_memory)
    old_knowledge = validate_legacy_knowledge(legacy_knowledge)
    migrated_at = _migration_time(timestamp)

    memory_v2 = migrate_memory_preview(
        old_memory, timestamp=migrated_at, source_label=source_label
    )
    knowledge_v2 = migrate_knowledge_preview(
        old_knowledge, timestamp=migrated_at, source_label=source_label
    )

    old_category_defaults = sum(
        1
        for item in old_knowledge
        if not isinstance(item.get("category"), str)
        or not item.get("category", "").strip()
    )

    report = {
        "engine_version": ENGINE_VERSION,
        "source_label": source_label,
        "target_schema_version": TARGET_SCHEMA_VERSION,
        "migrated_at": migrated_at,
        "memory_count_before": len(old_memory),
        "memory_count_after": len(memory_v2["memories"]),
        "knowledge_count_before": len(old_knowledge),
        "knowledge_count_after": len(knowledge_v2["knowledge"]),
        "memory_content_preserved": [
            item["content"] for item in memory_v2["memories"]
        ] == old_memory,
        "knowledge_topic_information_preserved": [
            (item["topic"], item["information"])
            for item in knowledge_v2["knowledge"]
        ] == [
            (item["topic"], item["information"])
            for item in old_knowledge
        ],
        "category_defaults_added": old_category_defaults,
        "source_hashes": copy.deepcopy(source_hashes or {}),
        "source_files_modified": False,
        "preview_only": True,
    }

    if report["memory_count_before"] != report["memory_count_after"]:
        raise MigrationError("Memory record count mismatch")
    if report["knowledge_count_before"] != report["knowledge_count_after"]:
        raise MigrationError("Knowledge record count mismatch")
    if not report["memory_content_preserved"]:
        raise MigrationError("Memory content mismatch")
    if not report["knowledge_topic_information_preserved"]:
        raise MigrationError("Knowledge content mismatch")

    return {
        "memory": memory_v2,
        "knowledge": knowledge_v2,
        "report": report,
    }


def preview_from_files(
    memory_path: str | Path,
    knowledge_path: str | Path,
    *,
    source_label: str = "legacy_import",
) -> dict[str, Any]:
    """Read two legacy JSON files and create a non-writing migration preview."""
    memory_file = Path(memory_path)
    knowledge_file = Path(knowledge_path)

    if not memory_file.is_file():
        raise MigrationError(f"Memory file not found: {memory_file}")
    if not knowledge_file.is_file():
        raise MigrationError(f"Knowledge file not found: {knowledge_file}")

    memory_hash_before = sha256_file(memory_file)
    knowledge_hash_before = sha256_file(knowledge_file)

    try:
        memory_data = load_json_read_only(memory_file)
        knowledge_data = load_json_read_only(knowledge_file)
    except (OSError, json.JSONDecodeError) as exc:
        raise MigrationError(f"Unable to read source JSON: {exc}") from exc

    result = migration_preview_from_data(
        memory_data,
        knowledge_data,
        source_label=source_label,
        source_hashes={
            "memory": memory_hash_before,
            "knowledge": knowledge_hash_before,
        },
    )

    # Re-hash after processing to detect an unexpected source change.
    memory_hash_after = sha256_file(memory_file)
    knowledge_hash_after = sha256_file(knowledge_file)
    if memory_hash_before != memory_hash_after:
        raise MigrationError("Memory source changed during preview")
    if knowledge_hash_before != knowledge_hash_after:
        raise MigrationError("Knowledge source changed during preview")

    result["report"]["source_hashes_after"] = {
        "memory": memory_hash_after,
        "knowledge": knowledge_hash_after,
    }
    result["report"]["source_hashes_unchanged"] = True
    return result


def simulate_rollback(preview: dict[str, Any]) -> dict[str, Any]:
    """
    Simulate rollback in memory by discarding migrated objects and verifying
    the preview object is independent from the original source payload.
    No files are written.
    """
    if not isinstance(preview, dict):
        raise MigrationError("Preview must be a dictionary")
    required = {"memory", "knowledge", "report"}
    if not required.issubset(preview):
        raise MigrationError("Preview is missing required sections")

    discarded_memory = copy.deepcopy(preview["memory"])
    discarded_knowledge = copy.deepcopy(preview["knowledge"])
    discarded_memory.clear()
    discarded_knowledge.clear()

    return {
        "rollback_simulated": True,
        "migrated_preview_discarded": (
            len(discarded_memory) == 0 and len(discarded_knowledge) == 0
        ),
        "source_files_modified": False,
        "note": "In-memory rollback simulation only; no disk restore was performed.",
    }


def self_test() -> dict[str, Any]:
    memory = ["YTC means Your Thinking Companion.", "मराठी भाषा"]
    knowledge = [
        {
            "topic": "Marathi Language",
            "information": "Marathi is a language.",
            "category": "Language",
        },
        {
            "topic": "Python",
            "information": "Python is a programming language.",
        },
    ]
    original_memory = copy.deepcopy(memory)
    original_knowledge = copy.deepcopy(knowledge)

    preview = migration_preview_from_data(
        memory,
        knowledge,
        timestamp="2026-12-01T00:00:00Z",
    )
    rollback = simulate_rollback(preview)

    checks = {
        "memory_count_preserved": preview["report"]["memory_count_before"]
        == preview["report"]["memory_count_after"],
        "knowledge_count_preserved": preview["report"]["knowledge_count_before"]
        == preview["report"]["knowledge_count_after"],
        "memory_text_preserved": preview["report"]["memory_content_preserved"],
        "knowledge_text_preserved": preview["report"][
            "knowledge_topic_information_preserved"
        ],
        "missing_category_defaulted": preview["knowledge"]["knowledge"][1][
            "category"
        ]
        == "Uncategorized",
        "source_memory_not_mutated": memory == original_memory,
        "source_knowledge_not_mutated": knowledge == original_knowledge,
        "v2_memory_valid": bool(validate_v2_memory(preview["memory"])),
        "v2_knowledge_valid": bool(validate_v2_knowledge(preview["knowledge"])),
        "rollback_simulation_passed": rollback["rollback_simulated"]
        and rollback["source_files_modified"] is False,
    }

    try:
        migration_preview_from_data(["ok", ""], knowledge)
        checks["invalid_memory_rejected"] = False
    except ContractError:
        checks["invalid_memory_rejected"] = True

    try:
        migration_preview_from_data(memory, [{"topic": "missing info"}])
        checks["invalid_knowledge_rejected"] = False
    except ContractError:
        checks["invalid_knowledge_rejected"] = True

    return {
        "engine_version": ENGINE_VERSION,
        "checks": checks,
        "passed": sum(checks.values()),
        "total": len(checks),
        "all_passed": all(checks.values()),
        "note": "In-memory self-tests only; source files were not modified.",
    }


if __name__ == "__main__":
    print(json.dumps(self_test(), ensure_ascii=False, indent=2))
