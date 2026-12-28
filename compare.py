"""Compare what the bill of materials says with what Odoo is running.

Usage: python3 compare.py [running-modules-file]
"""
import json
import re
import sys

SBOM = "evidence/odoo.cdx.json"
ON_DISK = "evidence/modules-on-disk.txt"
RUNNING = sys.argv[1] if len(sys.argv) > 1 else "evidence/modules-running.txt"

MANIFEST = re.compile(r"/odoo/addons/([^/]+)/__manifest__\.py$")


def read_list(path):
    """Read a text file with one module name per line into a set."""
    with open(path) as f:
        names = {line.strip() for line in f if line.strip()}
    if not names:
        sys.exit(f"{path} is empty. Missing evidence is not a pass.")
    return names


with open(SBOM) as f:
    entries = json.load(f)["components"]

on_disk = read_list(ON_DISK)
running = read_list(RUNNING)

# Everything the bill of materials names as software, not as a file.
components = {e["name"] for e in entries if e["type"] != "file"}

# Modules you could only work out by reading the file paths.
matches = [MANIFEST.search(e["name"]) for e in entries if e["type"] == "file"]
in_file_paths = {m.group(1) for m in matches if m}

# Running modules that the bill of materials names as components.
named = running & components

# Modules on disk that aren't running.
not_running = on_disk - running

# Modules running but not on disk. If this isn't empty, code is running
# that the image can't explain.
unexplained = running - on_disk

print(f"On disk in the image:              {len(on_disk)}")
print(f"Found in the SBOM's file paths:    {len(in_file_paths)}")
print(f"Running:                           {len(running)}")
print(f"Running and named as a component:  {len(named)}")
print(f"On disk but not running:           {len(not_running)}")
print(f"Running but not on disk:           {len(unexplained)}")
