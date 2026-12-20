#!/usr/bin/env python3
"""Builds index.json for the label gallery.

Layout (one directory per catalog entry):

    labels/<id>/meta.json            version, author, description, minAppVersion,
                                     optional category, tags, widthDots, heightDots
    labels/<id>/<file>.otptemplate.json

The display name is read from the template file itself (`name` field). The entry id is
the directory name; the version comes from meta.json.

Usage:
    python3 tools/build_index.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABELS_DIR = ROOT / "labels"
REQUIRED_META = ("version", "description")


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        sys.exit(f"Invalid JSON in {path}: {error}")


def collect() -> list[dict]:
    if not LABELS_DIR.is_dir():
        return []
    items: list[dict] = []
    seen: set[str] = set()
    for entry_dir in sorted(p for p in LABELS_DIR.iterdir() if p.is_dir()):
        if entry_dir.name.startswith("."):
            continue
        entry_id = entry_dir.name
        if entry_id in seen:
            sys.exit(f"duplicate label entry id '{entry_id}'")
        seen.add(entry_id)
        meta_path = entry_dir / "meta.json"
        if not meta_path.is_file():
            sys.exit(f"{entry_dir}: missing meta.json")
        meta = read_json(meta_path)
        missing = [key for key in REQUIRED_META if not str(meta.get(key, "")).strip()]
        if missing:
            sys.exit(f"{entry_dir}: meta.json must define {', '.join(missing)}")
        files = sorted(entry_dir.glob("*.otptemplate.json"))
        if len(files) != 1:
            sys.exit(
                f"{entry_dir}: expected exactly one .otptemplate.json, found {len(files)}"
            )
        template_file = files[0]
        template = read_json(template_file)
        if template.get("schema") != 2:
            sys.exit(f"{template_file}: unsupported template schema {template.get('schema')}")
        name = str(template.get("name", "")).strip()
        if not name:
            sys.exit(f"{template_file}: template name is empty")
        data = template_file.read_bytes()
        item = {
            "id": entry_id,
            "name": name,
            "version": str(meta["version"]),
            "author": str(meta.get("author", "")),
            "description": str(meta["description"]).strip(),
            "minAppVersion": str(meta.get("minAppVersion", "1.0.0")),
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "url": template_file.relative_to(ROOT).as_posix(),
        }
        category = str(meta.get("category", "")).strip()
        if category:
            item["category"] = category
        raw_tags = meta.get("tags", [])
        if not isinstance(raw_tags, list):
            sys.exit(f"{entry_dir}: meta.json tags must be a list")
        tags: list[str] = []
        for raw_tag in raw_tags:
            tag = str(raw_tag).strip()
            if tag and tag not in tags:
                tags.append(tag)
        if tags:
            item["tags"] = tags
        for key in ("widthDots", "heightDots"):
            value = meta.get(key, 0)
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                sys.exit(f"{entry_dir}: meta.json {key} must be a non-negative integer")
            if value:
                item[key] = value
        preview_file = entry_dir / "preview.png"
        if preview_file.is_file():
            item["preview"] = preview_file.relative_to(ROOT).as_posix()
        items.append(item)
    return sorted(items, key=lambda item: item["id"])


def write_index(items: list[dict]) -> None:
    path = ROOT / "index.json"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    generated_at = now
    if path.is_file():
        try:
            old = json.loads(path.read_text(encoding="utf-8"))
            if old.get("schema") == 1 and old.get("items") == items:
                generated_at = old.get("generatedAt", now)
        except json.JSONDecodeError:
            pass
    payload = {"schema": 1, "generatedAt": generated_at, "items": items}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"index.json: {len(items)} item(s)")


def main() -> None:
    write_index(collect())


if __name__ == "__main__":
    main()
