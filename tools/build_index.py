#!/usr/bin/env python3
"""Builds index.json for the label gallery.

Layout (one directory per catalog entry, nested folders allowed):

    filters.json                    optional declared filter values (categories,
                                     sizes, shapes, tags) published in index.json
    labels/<folder>/<id>/meta.json  version, author, description, minAppVersion,
                                     optional category, tags, shape, widthDots, heightDots
    labels/<folder>/<id>/<file>.otptemplate.json

Every directory under `labels/` that directly contains `meta.json` is treated as an
entry, regardless of nesting depth (for example `labels/templates/cafe_cup`,
`labels/borders/floral_frame`, `labels/icons/cat`). The display name is read from the
template file itself (`name` field). The entry id is the directory basename and must be
unique across the whole tree; the version comes from meta.json. `url` and `preview` in
index.json are paths relative to the repository root, so they include the nested folder.

Declared filters are merged with values found in per-label metadata, so the app can
refresh its filter menus by downloading index.json without reinstalling the app.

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
FILTERS_FILE = ROOT / "filters.json"
REQUIRED_META = ("version", "description")
FILTER_KEYS = ("kinds", "categories", "shapes", "sizes", "tags")
KIND_BY_FOLDER = {"templates": "Labels", "borders": "Borders", "icons": "Icons", "shapes": "Shapes"}


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        sys.exit(f"Invalid JSON in {path}: {error}")


def resolved_shape(meta: dict, entry_dir: Path) -> str:
    shape = meta.get("shape", "")
    if shape is None:
        shape = ""
    if not isinstance(shape, str):
        sys.exit(f"{entry_dir}: meta.json shape must be a string")
    shape = shape.strip()
    if shape:
        return shape
    width = meta.get("widthDots", 0)
    height = meta.get("heightDots", 0)
    if isinstance(width, int) and isinstance(height, int) and width > 0 and height > 0:
        if width > height:
            return "Landscape"
        if width < height:
            return "Portrait"
        return "Square"
    return ""


def read_filter_values(raw, name: str, path: Path) -> list[str]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        sys.exit(f"{path}: {name} must be a list")
    values: list[str] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, str):
            sys.exit(f"{path}: {name} entries must be strings")
        value = item.strip()
        if not value:
            sys.exit(f"{path}: {name} must not contain blank values")
        key = value.lower()
        if key in seen:
            sys.exit(f"{path}: {name} contains duplicate value '{value}'")
        seen.add(key)
        values.append(value)
    return values


def read_filter_sizes(raw, path: Path) -> list[dict]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        sys.exit(f"{path}: sizes must be a list")
    sizes: list[dict] = []
    seen: set[tuple[int, int]] = set()
    for item in raw:
        if not isinstance(item, dict):
            sys.exit(f"{path}: sizes entries must be objects")
        width = item.get("widthDots")
        height = item.get("heightDots")
        for key, value in (("widthDots", width), ("heightDots", height)):
            if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
                sys.exit(f"{path}: size {key} must be a positive integer")
        key = (width, height)
        if key in seen:
            sys.exit(f"{path}: duplicate size {width}x{height}")
        seen.add(key)
        size = {"widthDots": width, "heightDots": height}
        label = item.get("label", "")
        if label is not None:
            if not isinstance(label, str):
                sys.exit(f"{path}: size label must be a string")
            label = label.strip()
            if label:
                size["label"] = label
        sizes.append(size)
    return sizes


def read_filters() -> dict:
    if not FILTERS_FILE.is_file():
        return {}
    data = read_json(FILTERS_FILE)
    if not isinstance(data, dict):
        sys.exit(f"{FILTERS_FILE}: expected a JSON object")
    unknown = sorted(set(data) - set(FILTER_KEYS))
    if unknown:
        sys.exit(f"{FILTERS_FILE}: unknown key(s): {', '.join(unknown)}")
    filters: dict = {}
    kinds = read_filter_values(data.get("kinds"), "kinds", FILTERS_FILE)
    if kinds:
        filters["kinds"] = kinds
    categories = read_filter_values(data.get("categories"), "categories", FILTERS_FILE)
    if categories:
        filters["categories"] = categories
    shapes = read_filter_values(data.get("shapes"), "shapes", FILTERS_FILE)
    if shapes:
        filters["shapes"] = shapes
    tags = read_filter_values(data.get("tags"), "tags", FILTERS_FILE)
    if tags:
        filters["tags"] = tags
    sizes = read_filter_sizes(data.get("sizes"), FILTERS_FILE)
    if sizes:
        filters["sizes"] = sizes
    return filters


def collect() -> list[dict]:
    if not LABELS_DIR.is_dir():
        return []
    items: list[dict] = []
    seen: dict[str, Path] = {}
    entry_dirs: list[Path] = []
    for meta_path in LABELS_DIR.rglob("meta.json"):
        if not meta_path.is_file():
            continue
        entry_dir = meta_path.parent
        relative = entry_dir.relative_to(LABELS_DIR)
        if any(part.startswith(".") for part in relative.parts):
            continue
        entry_dirs.append(entry_dir)
    for entry_dir in sorted(entry_dirs, key=lambda p: p.relative_to(LABELS_DIR).as_posix()):
        entry_id = entry_dir.name
        if entry_id in seen:
            first = seen[entry_id].relative_to(ROOT).as_posix()
            second = entry_dir.relative_to(ROOT).as_posix()
            sys.exit(
                f"duplicate label entry id '{entry_id}' in {first} and {second}; "
                "entry ids must be unique across the labels tree"
            )
        seen[entry_id] = entry_dir
        meta_path = entry_dir / "meta.json"
        meta = read_json(meta_path)
        if not isinstance(meta, dict):
            sys.exit(f"{meta_path}: expected a JSON object")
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
        kind = meta.get("kind", "")
        if kind is None:
            kind = ""
        if not isinstance(kind, str):
            sys.exit(f"{entry_dir}: meta.json kind must be a string")
        kind = kind.strip()
        if not kind:
            relative_parts = entry_dir.relative_to(LABELS_DIR).parts
            folder = relative_parts[0].lower() if len(relative_parts) > 1 else ""
            kind = KIND_BY_FOLDER.get(folder, "Labels")
        item = {
            "id": entry_id,
            "kind": kind,
            "name": name,
            "version": str(meta["version"]),
            "author": str(meta.get("author", "")),
            "description": str(meta["description"]).strip(),
            "minAppVersion": str(meta.get("minAppVersion", "1.0.0")),
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "url": template_file.relative_to(ROOT).as_posix(),
        }
        category = meta.get("category", "")
        if category is None:
            category = ""
        if not isinstance(category, str):
            sys.exit(f"{entry_dir}: meta.json category must be a string")
        category = category.strip()
        if category:
            item["category"] = category
        raw_tags = meta.get("tags", [])
        if raw_tags is None:
            raw_tags = []
        if not isinstance(raw_tags, list):
            sys.exit(f"{entry_dir}: meta.json tags must be a list")
        tags: list[str] = []
        for raw_tag in raw_tags:
            tag = str(raw_tag).strip()
            if tag and tag not in tags:
                tags.append(tag)
        if tags:
            item["tags"] = tags
        shape = resolved_shape(meta, entry_dir)
        if shape:
            item["shape"] = shape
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


def write_index(items: list[dict], filters: dict) -> None:
    path = ROOT / "index.json"
    body = {
        "schema": 1,
        **filters,
        "items": items,
    }
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    generated_at = now
    if path.is_file():
        try:
            old = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(old, dict):
                old = {}
            old_body = {key: value for key, value in old.items() if key != "generatedAt"}
            if old_body == body:
                generated_at = old.get("generatedAt", now)
        except json.JSONDecodeError:
            pass
    payload = {"schema": 1, "generatedAt": generated_at, **filters, "items": items}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"index.json: {len(items)} item(s)")


def main() -> None:
    write_index(collect(), read_filters())


if __name__ == "__main__":
    main()
