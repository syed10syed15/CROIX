#!/usr/bin/env python3
"""Build and inspect a clean release, without modifying the source or checkpoint.

The local pattern scan detects common credential formats, not every possible
secret. Human review and deployment security checks are still required.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import zipfile

RELEASE = "Croix-Universal-Learning-Engine-Final"
ARCHIVE_NAME = "Croix-Universal-Learning-Engine-Final-Web-Mobile.zip"
IGNORED_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache",
                ".mypy_cache", ".ruff_cache", ".vite", "dist", "build", "htmlcov",
                ".gradle", ".idea", "__MACOSX", "generated_artifacts", "captures", ".kotlin"}
IGNORED_SUFFIXES = {".pyc", ".pyo", ".log", ".db", ".sqlite", ".sqlite3", ".zip",
                    ".bin", ".safetensors", ".pt", ".pth", ".onnx", ".litertlm", ".gguf",
                    ".part", ".jks", ".keystore", ".pem", ".apk", ".aab", ".bak", ".tmp"}
REQUIRED = {"README.md", ".env.example", "apps/api/app/main.py", "apps/web/package.json",
            "apps/api/app/planning/planner.py", "apps/api/app/diagnostics/provenance.py",
            "apps/api/migrations/versions/c33planner01_context_and_generated_probes.py",
            "tests/backend/test_grading_safeguards_v33.py", "docs/TESTING.md",
            "artifacts/release-verification.json", "TEST_REPORT.md", "KNOWN_LIMITATIONS.md",
            "ARCHITECTURE.md", "DATA_MIGRATION.md", "MOBILE_SETUP.md", "SECURITY.md",
            "docs/ACCEPTANCE_MATRIX_V44.md", "mobile/android/gradlew",
            "apps/api/migrations/versions/f44release01_sources_oauth.py",
            "tests/backend/test_release_v44.py"}
PATTERNS = {
    "provider_credential": re.compile(r"(?:gsk_|sk-(?:proj-)?|AIza)[A-Za-z0-9_-]{25,}"),
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "embedded_jwt": re.compile(r"eyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{16,}"),
    "credential_url": re.compile(r"(?:postgres(?:ql)?|mysql|redis)://[^\s/:]+:[^\s/@]{16,}@"),
}


def excluded(path: Path) -> bool:
    return (any(p in IGNORED_DIRS for p in path.parts)
        or path.name.startswith(".env") and path.name != ".env.example"
        or path.suffix.lower() in IGNORED_SUFFIXES
        or path.name in {".DS_Store", "local.properties", "key.properties", "keystore.properties"}
        or path.as_posix().startswith("mobile/android/app/src/main/assets/")
        or path.name.startswith(".coverage") or path.name == "coverage.json"
        or bool(re.search(r"\.(?:db|sqlite3?)(?:[-.]|$)", path.name)))


def source_files(root: Path) -> list[Path]:
    files = []
    for folder, dirs, names in __import__('os').walk(root, followlinks=False):
        base = Path(folder)
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRS and not (base/d).is_symlink())
        for name in sorted(names):
            path = base/name
            if not excluded(path.relative_to(root)):
                if path.is_symlink():
                    raise ValueError(f"Unexpected source symlink: {path.relative_to(root)}")
                files.append(path)
    return sorted(files)


def scan(files: list[Path], root: Path) -> list[dict]:
    hits = []
    for path in files:
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for rule, pattern in PATTERNS.items():
            for match in pattern.finditer(content):
                hits.append({"file":path.relative_to(root).as_posix(),
                             "line":content[:match.start()].count('\n')+1,"rule":rule})
        if path.name == '.env.example':
            for number, line in enumerate(content.splitlines(), 1):
                if '=' not in line or line.lstrip().startswith('#'):
                    continue
                name, value = line.split('=', 1)
                if re.search(r'(?:API_KEY|SECRET|PASSWORD|TOKEN)$', name.strip()):
                    value = value.strip().strip('\"\'')
                    if value and not value.lower().startswith(('change', 'replace', 'dev-only', '<')):
                        hits.append({"file":path.relative_to(root).as_posix(),"line":number,
                                     "rule":"nonplaceholder_environment_secret"})
    return hits


def build(source: Path, output: Path) -> dict:
    source, output = source.resolve(), output.resolve()
    stage, archive = output/RELEASE, output/ARCHIVE_NAME
    if output == source or source == stage or source in output.parents or stage.exists() or archive.exists():
        raise ValueError('Use an output outside the source with no existing final folder or ZIP')
    files = source_files(source)
    names = {p.relative_to(source).as_posix() for p in files}
    if missing := REQUIRED-names:
        raise ValueError('Missing release files: '+', '.join(sorted(missing)))
    if hits := scan(files, source):
        raise ValueError('Credential scan requires review (values withheld): '+json.dumps(hits))
    output.mkdir(parents=True, exist_ok=True)
    for path in files:
        target = stage/path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    manifests = {'MANIFEST.sha256','MANIFEST.sha256.json','artifacts/package-audit.json'}
    hashes = {p.relative_to(stage).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
              for p in source_files(stage) if p.relative_to(stage).as_posix() not in manifests}
    (stage/'MANIFEST.sha256.json').write_text(json.dumps(hashes, indent=2)+'\n')
    (stage/'MANIFEST.sha256').write_text(''.join(f'{digest}  {name}\n' for name,digest in hashes.items()))
    report = {'release':RELEASE, 'checked_at_utc':datetime.now(timezone.utc).isoformat(),
              'source_unchanged':True, 'version':'4.4.0-rc1', 'apk_included':False, 'content_hash_count':len(hashes), 'credential_pattern_hits':[],
              'environment_examples_only':True, 'private_databases_excluded':True,
              'dependency_and_build_caches_excluded':True,
              'scope':'Local pattern scan and archive integrity; not a penetration or dependency audit.'}
    (stage/'artifacts/package-audit.json').write_text(json.dumps(report, indent=2)+'\n')
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in source_files(stage):
            z.write(path, RELEASE+'/'+path.relative_to(stage).as_posix())
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:
            raise ValueError('ZIP integrity check failed')
        members = z.namelist()
        if any(not name.startswith(RELEASE+'/') or excluded(Path(name)) for name in members):
            raise ValueError('Unexpected release root or excluded file')
        if not {RELEASE+'/'+name for name in REQUIRED} <= set(members):
            raise ValueError('Required content missing from ZIP')
        for name, digest in hashes.items():
            if hashlib.sha256(z.read(RELEASE+'/'+name)).hexdigest() != digest:
                raise ValueError('Archive manifest mismatch: '+name)
    # Compare the tested source with every copied file, excluding regenerated manifests.
    for path in files:
        name = path.relative_to(source).as_posix()
        if name not in manifests and path.read_bytes() != (stage/name).read_bytes():
            raise ValueError('Copied source changed: '+name)
    return {**report, 'zip_integrity':'passed', 'required_files':'passed', 'manifest_verification':'passed',
            'file_count':len(members), 'archive':str(archive), 'bytes':archive.stat().st_size,
            'sha256':hashlib.sha256(archive.read_bytes()).hexdigest()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.source, args.output), indent=2))


if __name__ == '__main__':
    main()
