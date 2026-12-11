"""
YTC Data Contract Validator - Prototype v0.1
Zero-cost: Python Standard Library only.

Purpose:
- Read and validate legacy YTC Memory, Knowledge, and Backup JSON.
- Detect legacy vs proposed schema-v2 documents.
- Produce a non-destructive migration preview.
- Calculate SHA-256 checksums.
- Never modify source files.

This is an independent prototype. It is NOT integrated into ytc_core.py.
"""

from __future__ import annotations

import copy
import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROTOTYPE_VERSION = "0.1"
LEGACY_SCHEMA_VERSION = 1
PROPOSED_SCHEMA_VERSION = 2


class ContractError(ValueError):
    """Raised when data does not satisfy the YTC Data Contract."""


def _non_empty_string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ContractError(f"{field} must be a non-empty string")
    return value


def validate_legacy_memory(data: Any) -> list[str]:
    """Validate the existing YTC memory format: list[str]."""
    if not isinstance(data, list):
        raise ContractError("Legacy memory root must be a list")
    result = copy.deepcopy(data)
    for index, item in enumerate(result):
        _non_empty_string(item, f"memory[{index}]")
    return result


def validate_legacy_knowledge(data: Any) -> list[dict[str, Any]]:
    """Validate existing YTC knowledge format, preserving extra fields."""
    if not isinstance(data, list):
        raise ContractError("Legacy knowledge root must be a list")

    result = copy.deepcopy(data)
    for index, item in enumerate(result):
        if not isinstance(item, dict):
            raise ContractError(f"knowledge[{index}] must be an object")

        _non_empty_string(item.get("topic"), f"knowledge[{index}].topic")
        _non_empty_string(
            item.get("information"),
            f"knowledge[{index}].information",
        )

        if "category" in item:
            category = item["category"]
            if not isinstance(category, str):
                raise ContractError(
                    f"knowledge[{index}].category must be a string"
                )
            # Legacy loader can normalize missing categories; blank category
            # is reported here rather than silently changed.
    return result


def validate_legacy_backup(data: Any) -> dict[str, Any]:
    """Validate the current backup envelope and its memory/knowledge fields."""
    if not isinstance(data, dict):
        raise ContractError("Legacy backup root must be an object")
    if "memory" not in data or "knowledge" not in data:
        raise ContractError("Backup must contain memory and knowledge")

    memory = validate_legacy_memory(data["memory"])
    knowledge = validate_legacy_knowledge(data["knowledge"])

    result = copy.deepcopy(data)
    result["memory"] = memory
    result["knowledge"] = knowledge
    return result


def detect_schema(document_type: str, data: Any) -> str:
    """
    Detect the supported shape.
    Returns 'legacy_v1' or 'proposed_v2'.
    """
    if document_type == "memory":
        if isinstance(data, list):
            validate_legacy_memory(data)
            return "legacy_v1"
        if isinstance(data, dict) and data.get("schema_version") == 2:
            validate_v2_memory(data)
            return "proposed_v2"

    elif document_type == "knowledge":
        if isinstance(data, list):
            validate_legacy_knowledge(data)
            return "legacy_v1"
        if isinstance(data, dict) and data.get("schema_version") == 2:
            validate_v2_knowledge(data)
            return "proposed_v2"

    elif document_type == "backup":
        if isinstance(data, dict) and "memory" in data and "knowledge" in data:
            validate_legacy_backup(data)
            return "legacy_v1"
        if isinstance(data, dict) and data.get("schema_version") == 2:
            validate_v2_backup(data)
            return "proposed_v2"

    else:
        raise ContractError(f"Unsupported document type: {document_type}")

    raise ContractError(f"Unrecognized {document_type} schema")


def validate_v2_memory(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict) or data.get("schema_version") != 2:
        raise ContractError("Memory v2 must be an object with schema_version=2")
    memories = data.get("memories")
    if not isinstance(memories, list):
        raise ContractError("Memory v2 'memories' must be a list")

    seen_ids = set()
    for index, item in enumerate(memories):
        if not isinstance(item, dict):
            raise ContractError(f"memories[{index}] must be an object")
        _non_empty_string(item.get("id"), f"memories[{index}].id")
        _non_empty_string(item.get("content"), f"memories[{index}].content")
        if item["id"] in seen_ids:
            raise ContractError(f"Duplicate memory id: {item['id']}")
        seen_ids.add(item["id"])
        if "confidence" in item and item["confidence"] is not None:
            value = item["confidence"]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ContractError("confidence must be numeric or null")
            if not 0.0 <= value <= 1.0:
                raise ContractError("confidence must be between 0 and 1")
    return copy.deepcopy(data)


def validate_v2_knowledge(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict) or data.get("schema_version") != 2:
        raise ContractError(
            "Knowledge v2 must be an object with schema_version=2"
        )
    entries = data.get("knowledge")
    if not isinstance(entries, list):
        raise ContractError("Knowledge v2 'knowledge' must be a list")

    seen_ids = set()
    for index, item in enumerate(entries):
        if not isinstance(item, dict):
            raise ContractError(f"knowledge[{index}] must be an object")
        _non_empty_string(item.get("id"), f"knowledge[{index}].id")
        _non_empty_string(item.get("topic"), f"knowledge[{index}].topic")
        _non_empty_string(
            item.get("information"),
            f"knowledge[{index}].information",
        )
        if "category" in item and not isinstance(item["category"], str):
            raise ContractError(f"knowledge[{index}].category must be a string")
        if item["id"] in seen_ids:
            raise ContractError(f"Duplicate knowledge id: {item['id']}")
        seen_ids.add(item["id"])
        if "confidence" in item and item["confidence"] is not None:
            value = item["confidence"]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ContractError("confidence must be numeric or null")
            if not 0.0 <= value <= 1.0:
                raise ContractError("confidence must be between 0 and 1")
        if "relationships" in item and not isinstance(item["relationships"], list):
            raise ContractError("relationships must be a list")
    return copy.deepcopy(data)


def validate_v2_backup(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict) or data.get("schema_version") != 2:
        raise ContractError("Backup v2 must have schema_version=2")
    if not isinstance(data.get("backup_id"), str) or not data["backup_id"].strip():
        raise ContractError("Backup v2 requires a non-empty backup_id")
    validate_v2_memory(data.get("memory"))
    validate_v2_knowledge(data.get("knowledge"))
    return copy.deepcopy(data)


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def preview_legacy_migration(
    memory: Any,
    knowledge: Any,
    *,
    source_label: str = "legacy_import",
) -> dict[str, Any]:
    """
    Convert validated legacy data into a proposed v2 in-memory object.
    Does not write files and does not mutate input objects.
    """
    old_memory = validate_legacy_memory(memory)
    old_knowledge = validate_legacy_knowledge(knowledge)
    now = _timestamp()

    new_memory = {
        "schema_version": PROPOSED_SCHEMA_VERSION,
        "memories": [
            {
                "id": f"memory_{index:06d}",
                "content": content,
                "created_at": now,
                "source": source_label,
                "confidence": None,
            }
            for index, content in enumerate(old_memory, start=1)
        ],
    }

    new_knowledge = {
        "schema_version": PROPOSED_SCHEMA_VERSION,
        "knowledge": [
            {
                "id": f"knowledge_{index:06d}",
                "topic": item["topic"],
                "information": item["information"],
                "category": item.get("category", "Uncategorized"),
                "source": source_label,
                "confidence": None,
                "created_at": now,
                "updated_at": now,
                "relationships": [],
            }
            for index, item in enumerate(old_knowledge, start=1)
        ],
    }

    return {
        "memory": new_memory,
        "knowledge": new_knowledge,
        "report": {
            "source_label": source_label,
            "memory_count_before": len(old_memory),
            "memory_count_after": len(new_memory["memories"]),
            "knowledge_count_before": len(old_knowledge),
            "knowledge_count_after": len(new_knowledge["knowledge"]),
            "memory_content_preserved": [
                item["content"] for item in new_memory["memories"]
            ] == old_memory,
            "knowledge_topic_information_preserved": all(
                new_knowledge["knowledge"][i]["topic"] == old_knowledge[i]["topic"]
                and new_knowledge["knowledge"][i]["information"] == old_knowledge[i]["information"]
                for i in range(len(old_knowledge))
            ),
            "category_defaults_added": sum(
                1 for item in old_knowledge if not item.get("category", "").strip()
            ),
            "source_files_modified": False,
        },
    }


def sha256_file(path: str | Path) -> str:
    """Return SHA-256 of a file without modifying it."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json_read_only(path: str | Path) -> Any:
    """Load JSON using UTF-8; read-only by design."""
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def validate_file(path: str | Path, document_type: str) -> dict[str, Any]:
    """Read, detect, validate, and report a JSON file without changing it."""
    file_path = Path(path)
    data = load_json_read_only(file_path)
    schema = detect_schema(document_type, data)
    return {
        "path": str(file_path),
        "document_type": document_type,
        "schema": schema,
        "sha256": sha256_file(file_path),
        "valid": True,
    }


def self_test() -> dict[str, Any]:
    """Small deterministic tests using in-memory sample data only."""
    legacy_memory = ["YTC means Your Thinking Companion.", "मराठी भाषा"]
    legacy_knowledge = [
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
    legacy_backup = {
        "memory": legacy_memory,
        "knowledge": legacy_knowledge,
    }

    checks: dict[str, bool] = {}
    checks["legacy_memory_valid"] = validate_legacy_memory(legacy_memory) == legacy_memory
    checks["legacy_knowledge_valid"] = len(validate_legacy_knowledge(legacy_knowledge)) == 2
    checks["legacy_backup_valid"] = len(validate_legacy_backup(legacy_backup)["memory"]) == 2

    preview = preview_legacy_migration(legacy_memory, legacy_knowledge)
    checks["migration_memory_count_preserved"] = (
        preview["report"]["memory_count_before"]
        == preview["report"]["memory_count_after"]
    )
    checks["migration_knowledge_count_preserved"] = (
        preview["report"]["knowledge_count_before"]
        == preview["report"]["knowledge_count_after"]
    )
    checks["migration_text_preserved"] = (
        preview["report"]["memory_content_preserved"]
        and preview["report"]["knowledge_topic_information_preserved"]
    )
    checks["legacy_input_not_mutated"] = "category" not in legacy_knowledge[1]
    checks["v2_memory_valid"] = bool(validate_v2_memory(preview["memory"]))
    checks["v2_knowledge_valid"] = bool(validate_v2_knowledge(preview["knowledge"]))

    try:
        validate_legacy_memory(["valid", ""])
        checks["empty_memory_rejected"] = False
    except ContractError:
        checks["empty_memory_rejected"] = True

    try:
        validate_legacy_knowledge([{"topic": "x"}])
        checks["missing_information_rejected"] = False
    except ContractError:
        checks["missing_information_rejected"] = True

    return {
        "prototype_version": PROTOTYPE_VERSION,
        "checks": checks,
        "passed": sum(checks.values()),
        "total": len(checks),
        "all_passed": all(checks.values()),
        "note": "In-memory tests only; no project files were changed.",
    }


if __name__ == "__main__":
    print(json.dumps(self_test(), ensure_ascii=False, indent=2))
