#!/usr/bin/env python3
"""
Disk Visualiser — Filesystem Scanner
Scans available drives and builds a hierarchical JSON tree of folder sizes.
Usage:
    python scan.py                     # scan all drives, 8 levels deep
    python scan.py --drive C           # scan only C:
    python scan.py --depth 6           # limit to 6 levels
    python scan.py --drive D --depth 5
"""

import os
import sys
import json
import string
import shutil
import argparse
import webbrowser
from datetime import datetime


def detect_drives():
    """Detect all available drive letters on Windows."""
    drives = []
    for letter in string.ascii_uppercase:
        drive_path = f"{letter}:\\"
        if os.path.exists(drive_path):
            drives.append(letter)
    return drives


def format_size(size_bytes):
    """Human-readable file size."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if abs(size_bytes) < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} PB"


def scan_directory(path, current_depth, max_depth, progress_callback=None):
    """
    Recursively scan a directory up to max_depth levels.
    Returns a dict: { name, size, children[] }
    """
    name = os.path.basename(path) or path
    node = {
        "name": name,
        "size": 0,
        "children": []
    }

    if current_depth >= max_depth:
        # At max depth, just sum file sizes without recursing
        try:
            total = 0
            for entry in os.scandir(path):
                try:
                    if entry.is_file(follow_symlinks=False):
                        total += entry.stat(follow_symlinks=False).st_size
                    elif entry.is_dir(follow_symlinks=False):
                        # Sum directory contents quickly without building tree
                        total += _quick_size(entry.path)
                except (PermissionError, FileNotFoundError, OSError):
                    continue
            node["size"] = total
        except (PermissionError, FileNotFoundError, OSError):
            pass
        return node

    try:
        entries = list(os.scandir(path))
    except (PermissionError, FileNotFoundError, OSError):
        return node

    file_size = 0

    for entry in entries:
        try:
            if entry.is_file(follow_symlinks=False):
                file_size += entry.stat(follow_symlinks=False).st_size
            elif entry.is_dir(follow_symlinks=False):
                # Skip system junctions/symlinks that cause infinite loops
                if entry.is_symlink():
                    continue

                if progress_callback and current_depth <= 1:
                    progress_callback(entry.path)

                child = scan_directory(
                    entry.path,
                    current_depth + 1,
                    max_depth,
                    progress_callback
                )
                if child["size"] > 0:
                    node["children"].append(child)
        except (PermissionError, FileNotFoundError, OSError):
            continue

    # Size = own files + all children sizes
    children_size = sum(c["size"] for c in node["children"])
    node["size"] = file_size + children_size

    # Sort children by size descending
    node["children"].sort(key=lambda c: c["size"], reverse=True)

    return node


def _quick_size(path):
    """Quickly sum all file sizes in a directory tree without building a tree."""
    total = 0
    try:
        for entry in os.scandir(path):
            try:
                if entry.is_file(follow_symlinks=False):
                    total += entry.stat(follow_symlinks=False).st_size
                elif entry.is_dir(follow_symlinks=False) and not entry.is_symlink():
                    total += _quick_size(entry.path)
            except (PermissionError, FileNotFoundError, OSError):
                continue
    except (PermissionError, FileNotFoundError, OSError):
        pass
    return total


def scan_drive(drive_letter, max_depth, progress_callback=None):
    """Scan an entire drive and return its data structure."""
    drive_path = f"{drive_letter}:\\"
    print(f"\n{'='*60}")
    print(f"  Scanning drive {drive_letter}:")
    print(f"{'='*60}")

    # Get drive-level stats
    try:
        usage = shutil.disk_usage(drive_path)
        total_space = usage.total
        used_space = usage.used
        free_space = usage.free
        print(f"  Total: {format_size(total_space)}")
        print(f"  Used:  {format_size(used_space)}")
        print(f"  Free:  {format_size(free_space)}")
    except (PermissionError, FileNotFoundError, OSError) as e:
        print(f"  Warning: Could not get drive stats: {e}")
        total_space = 0
        used_space = 0
        free_space = 0

    print(f"  Scanning folders (up to {max_depth} levels deep)...")

    tree = scan_directory(drive_path, 0, max_depth, progress_callback)
    tree["name"] = f"{drive_letter}:"

    return {
        "name": f"{drive_letter}:",
        "total_space": total_space,
        "used_space": used_space,
        "free_space": free_space,
        "scanned_size": tree["size"],
        "children": tree["children"]
    }


def main():
    parser = argparse.ArgumentParser(
        description="Disk Visualiser — Scan filesystem and generate JSON for Sankey chart"
    )
    parser.add_argument(
        "--drive", "-d",
        type=str,
        default=None,
        help="Scan only this drive letter (e.g. C, D). Default: scan all drives."
    )
    parser.add_argument(
        "--depth",
        type=int,
        default=8,
        help="Maximum folder depth to scan (default: 8)"
    )
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="Don't auto-open the browser after scanning"
    )
    args = parser.parse_args()

    # Determine which drives to scan
    if args.drive:
        drive_letter = args.drive.upper().rstrip(":\\")
        if not os.path.exists(f"{drive_letter}:\\"):
            print(f"Error: Drive {drive_letter}: does not exist.")
            sys.exit(1)
        drives_to_scan = [drive_letter]
    else:
        drives_to_scan = detect_drives()
        if not drives_to_scan:
            print("Error: No drives detected.")
            sys.exit(1)

    print(f"\nDisk Visualiser Scanner")
    print(f"Drives to scan: {', '.join(d + ':' for d in drives_to_scan)}")
    print(f"Max depth: {args.depth}")

    # Progress callback
    scanned_count = [0]
    def progress(path):
        scanned_count[0] += 1
        # Truncate long paths for display
        display = path if len(path) <= 60 else path[:28] + "..." + path[-28:]
        print(f"  [{scanned_count[0]:>5}] {display}", end='\r')

    # Scan all drives
    result = {
        "scan_date": datetime.now().isoformat(timespec='seconds'),
        "max_depth": args.depth,
        "drives": {}
    }

    start_time = datetime.now()

    for drive in drives_to_scan:
        scanned_count[0] = 0
        drive_data = scan_drive(drive, args.depth, progress)
        result["drives"][f"{drive}:"] = drive_data
        print(f"\n  Done — scanned size: {format_size(drive_data['scanned_size'])}")

    elapsed = (datetime.now() - start_time).total_seconds()

    # Write output files
    script_dir = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(script_dir, "scan_data.json")
    js_path = os.path.join(script_dir, "scan_data.js")

    print(f"\n{'='*60}")

    # Write JSON (for HTTP serving / programmatic use)
    print(f"  Writing {json_path}...")
    json_str = json.dumps(result, ensure_ascii=False)
    with open(json_path, 'w', encoding='utf-8') as f:
        f.write(json_str)

    # Write JS (for file:// protocol — avoids CORS fetch issues)
    print(f"  Writing {js_path}...")
    with open(js_path, 'w', encoding='utf-8') as f:
        f.write(f"window.SCAN_DATA = {json_str};")

    file_size = os.path.getsize(json_path)
    js_size = os.path.getsize(js_path)
    print(f"  Output: {format_size(file_size)} (json) + {format_size(js_size)} (js)")
    print(f"  Total scan time: {elapsed:.1f}s")
    print(f"{'='*60}")

    # Auto-open browser
    if not args.no_open:
        html_path = os.path.join(script_dir, "index.html")
        if os.path.exists(html_path):
            url = f"file:///{html_path.replace(os.sep, '/')}"
            print(f"\n  Opening {url}")
            webbrowser.open(url)
        else:
            print(f"\n  Warning: {html_path} not found — skipping browser open")


if __name__ == "__main__":
    main()
