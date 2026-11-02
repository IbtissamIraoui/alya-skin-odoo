"""Run an Odoo CLI command with a narrow workaround for Codex's process-list restriction.

Only Process.children is wrapped. Normal behavior is preserved when process enumeration
works. When macOS denies process enumeration, an empty child list is returned. Always
use --workers=0 with this helper: no Odoo worker subprocesses are started.
"""

import runpy
import sys
from pathlib import Path

import psutil


_original_children = psutil.Process.children


def _children_without_process_list_permission(self, recursive=False):
    try:
        return _original_children(self, recursive=recursive)
    except PermissionError:
        return []


psutil.Process.children = _children_without_process_list_permission
odoo_bin = "/Users/safaaouard/odoo19/odoo/odoo-bin"
sys.path.insert(0, str(Path(odoo_bin).parent))
arguments = sys.argv[1:]
if not arguments or arguments[0] not in {"server", "shell"}:
    arguments.insert(0, "server")
sys.argv = ["odoo-bin", *arguments]
runpy.run_path(odoo_bin, run_name="__main__")
