#!/usr/bin/env python3
"""
pyUtils.py - A CLI utility for common file operations.

Usage:
    python pyUtils.py unzip [input_dir] [output_dir]

Supported formats:
    .zip        → extracted into output_dir/<name>/
    .tar.gz     → extracted into output_dir/<name>/
    .tgz        → extracted into output_dir/<name>/
    .gz         → decompressed as a single file into output_dir/

Examples:
    python pyUtils.py unzip                          # Uses current dir for both
    python pyUtils.py unzip "C:\\logs"               # Unzip from C:\\logs to current dir
    python pyUtils.py unzip "C:\\logs" "C:\\out"     # Unzip from C:\\logs to C:\\out
"""

import argparse
import gzip
import shutil
import sys
import tarfile
import zipfile
from pathlib import Path


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------

def _extract_zip(src: Path, dest: Path):
    with zipfile.ZipFile(src, "r") as zf:
        zf.extractall(dest)


def _extract_tar_gz(src: Path, dest: Path):
    with tarfile.open(src, "r:gz") as tf:
        tf.extractall(dest)


def _extract_gz(src: Path, dest: Path):
    """Plain .gz (single compressed file, e.g. app.log.gz → app.log)."""
    out_file = dest / src.stem          # strip .gz → e.g. "app.log"
    dest.mkdir(parents=True, exist_ok=True)
    with gzip.open(src, "rb") as f_in, open(out_file, "wb") as f_out:
        shutil.copyfileobj(f_in, f_out)


# ---------------------------------------------------------------------------
# Format registry  (order matters: .tar.gz must come before plain .gz)
# ---------------------------------------------------------------------------

FORMATS = [
    {
        "label":     ".tar.gz / .tgz",
        "match":     lambda p: p.name.endswith(".tar.gz") or p.suffix == ".tgz",
        "handler":   _extract_tar_gz,
        "dest_stem": lambda p: p.name[:-7] if p.name.endswith(".tar.gz") else p.stem,
        "flat":      False,   # extract into a named subfolder
    },
    {
        "label":     ".gz",
        "match":     lambda p: p.suffix == ".gz",
        "handler":   _extract_gz,
        "dest_stem": lambda p: None,    # gz handler manages its own output path
        "flat":      True,    # decompress directly into output_dir
    },
    {
        "label":     ".zip",
        "match":     lambda p: p.suffix == ".zip",
        "handler":   _extract_zip,
        "dest_stem": lambda p: p.stem,
        "flat":      False,
    },
]


def _find_format(path: Path):
    for fmt in FORMATS:
        if fmt["match"](path):
            return fmt
    return None


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def unzip_files(input_dir: str, output_dir: str) -> None:
    input_path  = Path(input_dir).resolve()
    output_path = Path(output_dir).resolve()

    if not input_path.exists():
        print(f"[error] Input directory does not exist: {input_path}")
        sys.exit(1)

    if not input_path.is_dir():
        print(f"[error] Input path is not a directory: {input_path}")
        sys.exit(1)

    output_path.mkdir(parents=True, exist_ok=True)

    candidates = [p for p in sorted(input_path.iterdir())
                  if p.is_file() and _find_format(p)]

    if not candidates:
        print(f"[info] No supported archive files found in: {input_path}")
        print(f"[info] Supported formats: .zip  .gz  .tar.gz  .tgz")
        return

    print(f"[info] Input  : {input_path}")
    print(f"[info] Output : {output_path}")
    print(f"[info] Found {len(candidates)} archive(s)\n")

    success, failed = 0, 0

    for src in candidates:
        fmt = _find_format(src)
        try:
            if fmt["flat"]:
                fmt["handler"](src, output_path)
                print(f"  [ok] {src.name}  →  {output_path / src.stem}  ({fmt['label']})")
            else:
                dest = output_path / fmt["dest_stem"](src)
                dest.mkdir(parents=True, exist_ok=True)
                fmt["handler"](src, dest)
                print(f"  [ok] {src.name}  →  {dest}  ({fmt['label']})")
            success += 1
        except Exception as e:
            print(f"  [fail] {src.name}  —  {e}  ({fmt['label']})")
            failed += 1

    print(f"\n[done] {success} extracted, {failed} failed.")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pyUtils.py",
        description="A CLI utility for common file operations.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    unzip_parser = subparsers.add_parser(
        "unzip",
        help="Extract all .zip / .gz / .tar.gz files in a directory.",
    )
    unzip_parser.add_argument(
        "input_dir",
        nargs="?",
        default=".",
        help="Directory containing archives (default: current directory)",
    )
    unzip_parser.add_argument(
        "output_dir",
        nargs="?",
        default=".",
        help="Directory to extract files into (default: current directory)",
    )

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "unzip":
        unzip_files(args.input_dir, args.output_dir)


if __name__ == "__main__":
    main()
