#!/usr/bin/env python3
"""Regenerates index.toml and updates pack.toml for Packwiz 1.1.0."""
import hashlib, os

REPO = os.path.dirname(os.path.abspath(__file__))
EXCLUDED_ROOT_FILES = {
    "pack.toml", "index.toml", ".gitignore", "README.md", "update_index.py",
    ".DS_Store", "packwiz-installer-bootstrap.jar",
}
EXCLUDED_DIRS = {".git", "__pycache__"}

PRESERVE_EXACT = {
    "essential/config.toml",
    "servers.dat",
    "options.txt",
    "config/iris.properties",
    "config/sodium-options.json",
    "config/voicechat/voicechat-client.properties",
    "config/xaerominimap.txt",
    "config/xaerominimap_entities.json",
    "config/jei/jei-client.ini",
}
PRESERVE_PREFIXES = (
    "config/xaero/",
    "config/voicechat/",
)
PRESERVE_SUFFIXES = (
    ".zip.txt",
)

def is_preserved(rel_posix):
    if rel_posix in PRESERVE_EXACT:
        return True
    if any(rel_posix.startswith(p) for p in PRESERVE_PREFIXES):
        return True
    if rel_posix.startswith("shaderpacks/") and rel_posix.endswith(PRESERVE_SUFFIXES):
        return True
    return False

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def toml_escape(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')

entries = []
for root, dirs, files in os.walk(REPO):
    dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS)
    for fn in sorted(files):
        if fn == ".DS_Store" or fn.endswith((".bak", ".old", ".tmp")):
            continue
        full = os.path.join(root, fn)
        rel = os.path.relpath(full, REPO).replace(os.sep, "/")
        if "/" not in rel and fn in EXCLUDED_ROOT_FILES:
            continue
        if rel.startswith("."):
            continue
        is_meta = rel.endswith(".pw.toml")
        preserve = (not is_meta) and is_preserved(rel)
        entries.append((rel, sha256_file(full), is_meta, preserve))

entries.sort(key=lambda x: x[0])

index_lines = ['hash-format = "sha256"\n']
for rel, digest, is_meta, preserve in entries:
    index_lines.append("[[files]]\n")
    index_lines.append(f'file = "{toml_escape(rel)}"\n')
    index_lines.append(f'hash = "{digest}"\n')
    if is_meta:
        index_lines.append("metafile = true\n")
    if preserve:
        index_lines.append("preserve = true\n")
    index_lines.append("\n")

index_path = os.path.join(REPO, "index.toml")
with open(index_path, "w", encoding="utf-8") as f:
    f.writelines(index_lines)

index_hash = sha256_file(index_path)

pack_toml = f'''name = "Iyukdong-3gil"
author = "Kimsch05n"
version = "1.0.0"
pack-format = "packwiz:1.1.0"

[index]
file = "index.toml"
hash-format = "sha256"
hash = "{index_hash}"

[versions]
fabric = "0.20.1"
minecraft = "26.3"
'''

with open(os.path.join(REPO, "pack.toml"), "w", encoding="utf-8") as f:
    f.write(pack_toml)

meta_cnt = sum(1 for e in entries if e[2])
pres_cnt = sum(1 for e in entries if e[3])
print(f"Generated index.toml: {len(entries)} files ({meta_cnt} Modrinth metafiles, {pres_cnt} preserved configs)")
print(f"Generated pack.toml: index sha256={index_hash}")
