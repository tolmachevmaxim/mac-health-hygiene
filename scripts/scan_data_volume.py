#!/usr/bin/env python3
"""Read-only, APFS-aware single-pass forensic disk scanner for /System/Volumes/Data."""
import argparse
import json
import os
import sys
import time
from collections import defaultdict

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("report", help="New private JSON file (must not exist)")
parser.add_argument("--root", default="/System/Volumes/Data", help="Directory to scan")
args = parser.parse_args()
ROOT = os.path.abspath(args.root)
OUT_PATH = args.report
if os.path.islink(ROOT) or not os.path.isdir(ROOT):
    parser.error("Choose an existing directory, not a symlink")
if os.path.lexists(OUT_PATH):
    parser.error("Report already exists")

root_st = os.lstat(ROOT)
ROOT_DEV = root_st.st_dev

seen_hardlinks = set()  # (dev, ino) for st_nlink > 1
skipped_paths = []

# Directory allocated/logical/count/latest mtime aggregated by prefix
dir_alloc = defaultdict(int)
dir_logical = defaultdict(int)
dir_files = defaultdict(int)
dir_mtime = defaultdict(float)

# Special trackers
top_files = []  # (alloc, logical, mtime, path)
pattern_totals = defaultdict(int)  # pattern_name -> alloc
pattern_items = defaultdict(list)  # pattern_name -> [(alloc, path)]
app_bundles = []  # (alloc, path)

# Age buckets in the current home (by mtime)
NOW = time.time()
age_buckets = defaultdict(int)  # bucket -> alloc

HOME_PARTS = tuple(os.path.expanduser("~").strip("/").split("/"))

PATTERN_DIR_NAMES = {
    ".git": "git",
    "node_modules": "node_modules",
    "venv": "venv",
    ".venv": "venv",
    "__pycache__": "pycache",
    ".next": "build_cache",
    "target": "build_cache",
    "DerivedData": "build_cache",
}

total_alloc = 0
total_logical = 0
total_files = 0
total_dirs = 0
hardlink_dedup_bytes = 0
t0 = time.time()

def record_path(rel_parts, alloc, logical, mtime):
    # Always record depth 1 and depth 2 from Data root
    n = len(rel_parts)
    if n >= 1:
        p1 = "/" + rel_parts[0]
        dir_alloc[p1] += alloc
        dir_logical[p1] += logical
        dir_files[p1] += 1
        if mtime > dir_mtime[p1]:
            dir_mtime[p1] = mtime
    if n >= 2:
        p2 = "/" + rel_parts[0] + "/" + rel_parts[1]
        dir_alloc[p2] += alloc
        dir_logical[p2] += logical
        dir_files[p2] += 1
        if mtime > dir_mtime[p2]:
            dir_mtime[p2] = mtime
    if n >= 3:
        p3 = "/" + rel_parts[0] + "/" + rel_parts[1] + "/" + rel_parts[2]
        # Record depth 3 for user homes, /private/var/*, /Library/*, /opt/*, /System/*
        if rel_parts[0] in ("Users", "private", "Library", "opt", "System", "Applications"):
            dir_alloc[p3] += alloc
            dir_logical[p3] += logical
            dir_files[p3] += 1
            if mtime > dir_mtime[p3]:
                dir_mtime[p3] = mtime
    if n >= 4 and rel_parts[:2] == HOME_PARTS:
        p4 = "/" + "/".join(rel_parts[:4])
        dir_alloc[p4] += alloc
        dir_logical[p4] += logical
        dir_files[p4] += 1
        if mtime > dir_mtime[p4]:
            dir_mtime[p4] = mtime
    if n >= 5 and rel_parts[:2] == HOME_PARTS and rel_parts[2] in ("Library", ".t3", ".codex", ".claude", ".cache", ".local", "Projects", "Documents"):
        p5 = "/" + "/".join(rel_parts[:5])
        dir_alloc[p5] += alloc
        dir_logical[p5] += logical
        dir_files[p5] += 1
        if mtime > dir_mtime[p5]:
            dir_mtime[p5] = mtime


sys.setrecursionlimit(3000)

def walk(abs_path, rel_parts, in_pattern=False, in_app=False):
    global total_alloc, total_logical, total_files, total_dirs, hardlink_dedup_bytes
    total_dirs += 1
    subtree_alloc = 0
    try:
        it = os.scandir(abs_path)
    except PermissionError:
        skipped_paths.append("/" + "/".join(rel_parts))
        return 0
    except OSError:
        skipped_paths.append("/" + "/".join(rel_parts))
        return 0

    with it:
        for entry in it:
            name = entry.name
            try:
                st = entry.stat(follow_symlinks=False)
            except OSError:
                skipped_paths.append(entry.path)
                continue

            # Stay on Data volume
            if st.st_dev != ROOT_DEV:
                continue

            mode = st.st_mode
            # Directory (not symlink)
            if (mode & 0o170000) == 0o040000:
                child_parts = rel_parts + (name,)
                # Check pattern / app boundary
                is_pat_root = (not in_pattern) and (name in PATTERN_DIR_NAMES)
                is_app_root = (not in_app) and name.endswith(".app")
                child_alloc = walk(
                    entry.path,
                    child_parts,
                    in_pattern=in_pattern or is_pat_root,
                    in_app=in_app or is_app_root,
                )
                subtree_alloc += child_alloc
                if is_pat_root and child_alloc > 0:
                    pat = PATTERN_DIR_NAMES[name]
                    pattern_totals[pat] += child_alloc
                    if child_alloc >= 20 * 1024 * 1024:  # >= 20 MiB
                        pattern_items[pat].append((child_alloc, "/" + "/".join(child_parts)))
                if is_app_root and child_alloc >= 50 * 1024 * 1024:  # >= 50 MiB
                    app_bundles.append((child_alloc, "/" + "/".join(child_parts)))
            else:
                # File or symlink
                total_files += 1
                alloc = st.st_blocks * 512
                logical = st.st_size
                if st.st_nlink > 1:
                    key = (st.st_dev, st.st_ino)
                    if key in seen_hardlinks:
                        hardlink_dedup_bytes += alloc
                        continue
                    seen_hardlinks.add(key)

                total_alloc += alloc
                total_logical += logical
                subtree_alloc += alloc

                mtime = st.st_mtime
                if rel_parts:
                    record_path(rel_parts, alloc, logical, mtime)
                else:
                    record_path((name,), alloc, logical, mtime)

                if alloc >= 150 * 1024 * 1024:  # >= 150 MiB
                    full_rel = "/" + "/".join(rel_parts + (name,))
                    top_files.append((alloc, logical, mtime, full_rel))

                if len(rel_parts) >= 2 and rel_parts[:2] == HOME_PARTS:
                    age_days = (NOW - mtime) / 86400.0
                    if age_days <= 30:
                        age_buckets["<=30d"] += alloc
                    elif age_days <= 90:
                        age_buckets["31-90d"] += alloc
                    elif age_days <= 180:
                        age_buckets["91-180d"] += alloc
                    elif age_days <= 365:
                        age_buckets["181-365d"] += alloc
                    else:
                        age_buckets[">365d"] += alloc

    return subtree_alloc

walk(ROOT, ())
elapsed = time.time() - t0

# Filter dir stats to keep JSON compact (only dirs >= 25 MiB or depth <= 2)
dirs_out = {}
for p, a in dir_alloc.items():
    depth = p.count("/")
    if depth <= 2 or a >= 25 * 1024 * 1024:
        dirs_out[p] = {
            "alloc": a,
            "logical": dir_logical[p],
            "files": dir_files[p],
            "mtime": int(dir_mtime[p]),
        }

top_files.sort(reverse=True)
app_bundles.sort(reverse=True)
for k in pattern_items:
    pattern_items[k].sort(reverse=True)
    pattern_items[k] = pattern_items[k][:40]

result = {
    "root": ROOT,
    "elapsed_sec": round(elapsed, 2),
    "total_alloc": total_alloc,
    "total_logical": total_logical,
    "total_files": total_files,
    "total_dirs": total_dirs,
    "hardlink_dedup_bytes": hardlink_dedup_bytes,
    "skipped_count": len(skipped_paths),
    "skipped_sample": skipped_paths[:100],
    "age_buckets_home": dict(age_buckets),
    "pattern_totals": dict(pattern_totals),
    "pattern_items": dict(pattern_items),
    "app_bundles_top60": app_bundles[:60],
    "top_files_100": top_files[:100],
    "dirs": dirs_out,
}

with open(OUT_PATH, "x", opener=lambda path, flags: os.open(path, flags, 0o600)) as f:
    json.dump(result, f)

print(f"DONE in {elapsed:.1f}s | total_alloc={total_alloc/1024**3:.2f} GiB ({total_alloc/1e9:.2f} GB) | logical={total_logical/1024**3:.2f} GiB | files={total_files} | dirs={total_dirs} | skipped={len(skipped_paths)}")
