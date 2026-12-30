# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Record and recheck selected inputs or outputs before an independent comparison."""
from argparse import ArgumentParser
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PureWindowsPath


def digest(file):
    h = hashlib.sha256()
    with file.open("rb") as reader:
        for part in iter(lambda: reader.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


def local(root, key):
    if (not isinstance(key, str) or not key or PureWindowsPath(key).anchor
            or ":" in key or "\\" in key or any(s in ("", ".", "..") for s in key.split("/"))):
        raise ValueError(f"Expected a relative path below the work folder: {key!r}")
    p = root
    for name in key.split("/"):
        p /= name
        if p.is_symlink() or p.resolve(strict=True) != p:
            raise ValueError(f"Unexpected link in {key}")
    return p


def collect(root, paths, output):
    if not isinstance(paths, list) or not paths:
        raise ValueError("Select at least one relative file or directory")
    files = set()
    root = root.resolve(strict=True)
    output = output.resolve()

    def add(file):
        if output.is_relative_to(file):
            raise ValueError("Place the manifest outside the selected files")
        if file.is_symlink() or file.resolve(strict=True) != file:
            raise ValueError(f"Unexpected link: {file}")
        if file.is_file():
            key = file.relative_to(root).as_posix()
            local(root, key)
            files.add(key)
        elif file.is_dir():
            children = list(file.iterdir())
            if not children:
                raise ValueError(f"Empty selected directory: {file}")
            for child in children:
                add(child)
        else:
            raise ValueError(f"Expected a regular file or folder: {file}")

    for name in paths:
        add(local(root, name))
    return {name: digest(root / name) for name in sorted(files)}


def create(root, paths, output):
    if output.exists():
        raise FileExistsError(output)
    files = collect(root, paths, output)
    data = dict(format="avatar-files/v1", utc=datetime.now(timezone.utc).isoformat(),
                selected=paths, sha256=files)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return len(files)


def verify(root, manifest):
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("format") != "avatar-files/v1":
        raise ValueError("Unknown manifest format")
    expected = data["sha256"]
    if not isinstance(expected, dict) or not expected:
        raise ValueError("Expected file digests")
    actual = collect(root, data["selected"], manifest)
    changed = sorted(k for k in actual.keys() | expected.keys()
                     if k not in actual or actual[k] != expected.get(k))
    if changed:
        raise ValueError("Files changed: " + ", ".join(changed))
    return len(actual)


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--root", default=Path.cwd(), type=Path)
    cmd = p.add_subparsers(dest="action", required=True)
    make = cmd.add_parser("create")
    make.add_argument("manifest", type=Path)
    make.add_argument("files", nargs="+")
    check = cmd.add_parser("verify")
    check.add_argument("manifest", type=Path)
    a = p.parse_args()
    try:
        n = (create(a.root, a.files, a.manifest) if a.action == "create"
             else verify(a.root, a.manifest))
    except (OSError, ValueError, KeyError, TypeError) as err:
        p.error(str(err))
    print(a.action, n, "files. Manifest SHA-256", digest(a.manifest))


if __name__ == "__main__":
    main()
