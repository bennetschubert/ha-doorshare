"""Lightweight checks for frontend syntax, translations, and diagnostics."""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any

from custom_components.doorshare.diagnostics import build_diagnostics_data
from custom_components.doorshare.links import LinkRegistry

ROOT = Path(__file__).resolve().parent.parent
CARD_JS = ROOT / "custom_components" / "doorshare" / "www" / "doorshare-card.js"
TRANSLATIONS_DIR = ROOT / "custom_components" / "doorshare" / "translations"


def _flatten_keys(obj: dict[str, Any], prefix: str = "") -> set[str]:
    keys: set[str] = set()
    for k, v in obj.items():
        path = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            keys |= _flatten_keys(v, path)
        else:
            keys.add(path)
    return keys


def test_card_js_syntax() -> None:
    """Verify doorshare-card.js passes Node syntax checking."""
    node = shutil.which("node")
    if node is None:
        return
    res = subprocess.run(  # noqa: S603
        [node, "--check", str(CARD_JS)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, res.stderr


def test_card_translations_in_sync() -> None:
    """Verify all 6 languages in CARD_STRINGS and BACKEND_ERROR_MAP are synced."""
    text = CARD_JS.read_text(encoding="utf-8")
    langs = re.findall(r"^  (en|de|fr|es|nl|it): \{", text, re.M)
    blocks = re.split(r"^  (?:en|de|fr|es|nl|it): \{", text, flags=re.M)[1:]
    assert langs == ["en", "de", "fr", "es", "nl", "it"]

    key_sets: dict[str, set[str]] = {}
    for lang, blk in zip(langs, blocks, strict=True):
        body = blk[: blk.find("\n  },")]
        key_sets[lang] = set(re.findall(r"^\s+(\w+):", body, re.M))

    base = key_sets["en"]
    for lang, keys in key_sets.items():
        assert keys == base, (
            f"CARD_STRINGS[{lang!r}] mismatch: "
            f"missing={sorted(base - keys)}, extra={sorted(keys - base)}"
        )

    mapped_errors = set(re.findall(r':\s*"(err_\w+)"', text))
    assert mapped_errors <= base, f"Missing error keys: {sorted(mapped_errors - base)}"


def test_ha_translations_in_sync() -> None:
    """Verify all Home Assistant translation JSON files match en.json."""
    en_data = json.loads((TRANSLATIONS_DIR / "en.json").read_text(encoding="utf-8"))
    base_keys = _flatten_keys(en_data)

    for path in sorted(TRANSLATIONS_DIR.glob("*.json")):
        if path.name == "en.json":
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        keys = _flatten_keys(data)
        assert keys == base_keys, (
            f"{path.name} mismatch: "
            f"missing={sorted(base_keys - keys)}, extra={sorted(keys - base_keys)}"
        )


def test_diagnostics_never_leaks_secrets() -> None:
    """Verify diagnostics output omits tokens, PINs, hashes, and base URLs."""
    reg = LinkRegistry()
    link = reg.create_link(
        label="Cleaner",
        doors=["lock.front_door"],
        pin_required=True,
        pin="4829",
    )
    snap = build_diagnostics_data(
        {"base_url": "https://secret-home.example.com"},
        reg,
    )
    dumped = json.dumps(snap)

    assert link.token not in dumped
    assert "4829" not in dumped
    assert (link.pin_hash or "x") not in dumped
    assert "secret-home.example.com" not in dumped
    assert "Cleaner" not in dumped
    assert '"label"' not in dumped
    assert snap["custom_base_url_configured"] is True
    assert snap["active_link_count"] == 1


def test_docs_links_and_media_exist() -> None:
    """Verify all local doc and media links in README.md and docs/*.md exist."""
    repo_blob = "https://github.com/bennetschubert/ha-doorshare/blob/main/"
    md_files = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]

    for md_file in md_files:
        text = md_file.read_text(encoding="utf-8")
        targets = re.findall(r'src="([^"]+)"|\]\(([^)#]+)\)', text)
        for src_target, md_target in targets:
            raw = src_target or md_target
            if raw.startswith(repo_blob):
                rel = raw.removeprefix(repo_blob)
                assert (ROOT / rel).exists(), f"{md_file.name}: missing {rel}"
                continue
            if raw.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (md_file.parent / raw).resolve()
            assert resolved.exists(), f"{md_file.name}: broken link {raw}"


def test_manifest_keys_sorted_and_requirements_declared() -> None:
    """Verify manifest.json follows hassfest key ordering and declares segno."""
    manifest_path = ROOT / "custom_components" / "doorshare" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    keys = list(manifest.keys())
    assert keys[:2] == ["domain", "name"]
    assert keys[2:] == sorted(keys[2:])
    assert any(req.startswith("segno") for req in manifest.get("requirements", []))
