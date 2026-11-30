#!/usr/bin/env python3
"""Personal profile toolkit: audit / check / export.

Only the Python standard library is used. No network calls, no telemetry,
no third-party services. Everything stays on this machine.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

SCHEMA_PREFIX = "portable-personal-profile/"
TEXT_SUFFIXES = {".md", ".txt", ".json", ".yaml", ".yml", ".toml"}
SKIP_DIRS = {".git", "dist", "node_modules", "__pycache__", ".venv", ".idea"}
# Only files that literally contain regex source or field-name inventories are
# excluded; every content file is scanned.
SKIP_FILES = {"profile.py", "SETUP.md"}

ALLOWLIST_DOMAINS = (
    "example.com", "example.org", "example.net",
    "users.noreply.github.com", "github.com", "gitee.com",
)

SENSITIVE_PATTERNS = [
    ("email", re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+\.[\w.-]{2,}(?![\w.-])")),
    ("cn_mobile", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")),
    ("cn_id_card", re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")),
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("github_token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("generic_api_key", re.compile(r"\b(?:sk|api)[-_][A-Za-z0-9]{24,}\b")),
    ("gitee_access_token", re.compile(
        r"(?i)(?:access_token|gitee_token)\s*[:=]\s*['\"]?([a-f0-9]{32})\b"
    )),
    ("ipv4", re.compile(r"(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?!\d)")),
    ("cn_pii_value", re.compile(
        r"(?:现居|住址|就职于|任职于|毕业于|身份证号|手机号|真实姓名)\s*[:：]\s*([^\n]{1,40})"
    )),
]

PLACEHOLDERS = ("填写", "待补", "todo", "tbd", "[", "略", "略去", "不填", "占位", "—", "-")

THIRD_PARTY = re.compile(
    r"!\[[^\]]*\]\(https?://|"
    r"\b(?:shields\.io|img\.shields\.io|github-readme-stats|visitor-badge|profile-counter)\b",
    re.IGNORECASE,
)

REQUIRED_EXCLUSIONS = {
    "real_name", "email", "phone", "location", "employer",
    "school", "government_id", "photo",
}


def iter_text_files(root: Path):
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.name in SKIP_FILES:
            continue
        if path.suffix.lower() in TEXT_SUFFIXES or path.name == ".gitignore":
            yield path


def mask(value: str) -> str:
    value = value.strip()
    if len(value) <= 6:
        return value[:2] + "***"
    return value[:3] + "***" + value[-2:]


def scan_text(text: str):
    findings = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for kind, pattern in SENSITIVE_PATTERNS:
            for match in pattern.finditer(line):
                value = match.group(1) if match.groups() else match.group(0)
                if not value.strip():
                    continue
                if kind == "email" and any(d in value.lower() for d in ALLOWLIST_DOMAINS):
                    continue
                if kind == "ipv4" and value.startswith(("0.", "127.", "255.")):
                    continue
                if kind == "cn_pii_value" and any(p in value.lower() for p in PLACEHOLDERS):
                    continue
                findings.append((lineno, kind, mask(value)))
    return findings


def cmd_audit(root: Path) -> int:
    total = 0
    for path in iter_text_files(root):
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        findings = scan_text(text)
        for lineno, kind, sample in findings:
            total += 1
            print(f"[FAIL] {path.relative_to(root)}:{lineno}  {kind}  {sample}")
    if total:
        print(f"\n{total} potential sensitive item(s) found. Do NOT push.")
        return 1
    print("[OK] No sensitive values detected in the public layer.")
    return 0


def cmd_check(root: Path) -> int:
    problems = []

    profile_path = root / "profile.json"
    if not profile_path.exists():
        print("[FAIL] profile.json missing")
        return 1
    try:
        data = json.loads(profile_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"[FAIL] profile.json is not valid JSON: {exc}")
        return 1

    if not str(data.get("schema", "")).startswith(SCHEMA_PREFIX):
        problems.append("schema must start with " + SCHEMA_PREFIX)
    if data.get("source_of_truth") != "profile.json":
        problems.append("source_of_truth must be profile.json")
    if data.get("identity", {}).get("display_name") is not None:
        problems.append("identity.display_name must be null (anonymous mode)")
    missing = REQUIRED_EXCLUSIONS - set(data.get("excluded_fields", []))
    if missing:
        problems.append("excluded_fields missing: " + ", ".join(sorted(missing)))
    for view in data.get("views", []):
        if not (root / view).exists():
            problems.append(f"declared view missing: {view}")
    if not (root / "context.md").exists():
        problems.append("context.md missing")

    gitignore = root / ".gitignore"
    gi = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
    for needle in ("dist/", "private", "*.local.md"):
        if needle not in gi:
            problems.append(f".gitignore should contain {needle}")

    for path in iter_text_files(root):
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if THIRD_PARTY.search(text):
            problems.append(f"external/tracking resource referenced in {path.relative_to(root)}")

    for item in problems:
        print("[FAIL] " + item)
    if problems:
        print(f"\n{len(problems)} consistency problem(s).")
        return 1
    print("[OK] Structure, exclusions, .gitignore and zero-external-resource rules all pass.")
    return 0


def cmd_export(root: Path, private: Path | None, out: Path) -> int:
    public_file = root / "context.md"
    if not public_file.exists():
        print("[FAIL] context.md missing")
        return 1
    public_text = public_file.read_text(encoding="utf-8").strip()

    private_text = None
    if private is not None:
        if not private.exists():
            print(f"[FAIL] private file not found: {private}")
            return 1
        private_text = private.read_text(encoding="utf-8").strip()

    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    lines = [
        "# 上下文包（本地生成 · 勿提交 · 勿整份上传）",
        "",
        f"- 生成时间：{stamp}",
        "- 公开层：context.md（脱敏）",
        "- 私有层：" + (str(private) if private_text else "未包含"),
        "- 说明：本文件由 scripts/profile.py 在本机合并生成，不含任何网络请求。",
        "- 使用建议：只把需要的段落逐条粘贴到目标平台，不要整份上传；用完删除。",
        "",
        "---",
        "",
        "## 一、公开层上下文",
        "",
        public_text,
        "",
    ]
    if private_text:
        lines += [
            "> 以下为私有层内容，含完整个人信息。请勿提交、请勿公开发布。",
            "",
            "---",
            "",
            "## 二、私有层上下文",
            "",
            private_text,
            "",
        ]
    else:
        lines += ["_未提供私有层，本次仅导出公开层。_", ""]

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] Wrote {out} ({out.stat().st_size} bytes). Local only.")
    return 0


def main() -> int:
    default_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Portable personal profile toolkit")
    parser.add_argument("command", choices=("audit", "check", "export"))
    parser.add_argument("root", nargs="?", default=str(default_root), help="public repo root")
    parser.add_argument("--private", type=Path, help="path to private-context.md")
    parser.add_argument("--out", type=Path, help="export destination")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"[FAIL] not a directory: {root}")
        return 1
    if args.command == "audit":
        return cmd_audit(root)
    if args.command == "check":
        return cmd_check(root)
    out = args.out or (root / "dist" / "context-bundle.md")
    return cmd_export(root, args.private, out)


if __name__ == "__main__":
    sys.exit(main())
