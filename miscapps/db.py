"""Database and desktop entry scanning for MiscApps."""

import json
import os
import glob
import subprocess
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional


DATA_DIR = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "miscapps"
DB_FILE = DATA_DIR / "apps.json"

DESKTOP_DIRS = [
    Path("/usr/share/applications"),
    Path("/usr/local/share/applications"),
    Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "applications",
    Path(os.environ.get("XDG_DATA_DIRS", "/usr/share:/usr/local/share").split(":")[0]) / "applications",
]


@dataclass
class MiscApp:
    id: str
    name: str
    exec_cmd: str
    description: str = ""
    github: str = ""
    icon_name: str = ""
    desktop_file: str = ""
    categories: str = ""

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "MiscApp":
        return MiscApp(**{k: v for k, v in d.items() if k in MiscApp.__dataclass_fields__})


@dataclass
class DesktopEntry:
    """Represents a parsed .desktop file from the system."""
    name: str
    exec_cmd: str
    comment: str = ""
    icon: str = ""
    categories: str = ""
    path: str = ""
    no_display: bool = False

    def clean_exec(self) -> str:
        """Strip field codes like %u %f %F %U from exec string."""
        import re
        return re.sub(r'\s*%[a-zA-Z]', '', self.exec_cmd).strip()


def parse_desktop_file(filepath: str) -> Optional[DesktopEntry]:
    """Parse a .desktop file and return a DesktopEntry or None."""
    entry = DesktopEntry(name="", exec_cmd="", path=filepath)
    in_desktop_entry = False

    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if line == "[Desktop Entry]":
                    in_desktop_entry = True
                    continue
                if line.startswith("[") and line != "[Desktop Entry]":
                    if in_desktop_entry:
                        break  # past the Desktop Entry section
                    continue
                if not in_desktop_entry or "=" not in line or line.startswith("#"):
                    continue

                key, _, value = line.partition("=")
                key = key.strip()
                value = value.strip()

                if key == "Name":
                    entry.name = value
                elif key == "Exec":
                    entry.exec_cmd = value
                elif key == "Comment":
                    entry.comment = value
                elif key == "Icon":
                    entry.icon = value
                elif key == "Categories":
                    entry.categories = value
                elif key == "NoDisplay":
                    entry.no_display = value.lower() == "true"
                elif key == "Type":
                    if value != "Application":
                        return None

        if not entry.name or not entry.exec_cmd:
            return None
        return entry

    except (OSError, PermissionError):
        return None


def scan_desktop_entries(query: str = "") -> list[DesktopEntry]:
    """Scan system desktop dirs and return matching entries."""
    results = []
    seen_names = set()
    query_lower = query.lower()

    for desktop_dir in DESKTOP_DIRS:
        if not desktop_dir.exists():
            continue
        for filepath in sorted(desktop_dir.glob("*.desktop")):
            entry = parse_desktop_file(str(filepath))
            if entry is None or entry.no_display:
                continue
            if entry.name in seen_names:
                continue
            if query and query_lower not in entry.name.lower() and query_lower not in entry.comment.lower():
                continue
            seen_names.add(entry.name)
            results.append(entry)

    results.sort(key=lambda e: e.name.lower())
    return results


def load_db() -> list[MiscApp]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not DB_FILE.exists():
        return []
    try:
        with open(DB_FILE) as f:
            data = json.load(f)
        return [MiscApp.from_dict(d) for d in data]
    except (json.JSONDecodeError, KeyError, TypeError):
        return []


def save_db(apps: list[MiscApp]):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(DB_FILE, "w") as f:
        json.dump([a.to_dict() for a in apps], f, indent=2)


def launch_app(app: MiscApp):
    """Launch the app using its exec command."""
    cmd = app.exec_cmd
    # Strip field codes
    import re
    cmd = re.sub(r'\s*%[a-zA-Z]', '', cmd).strip()
    try:
        subprocess.Popen(
            cmd,
            shell=True,
            start_new_session=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception as e:
        raise RuntimeError(f"Failed to launch '{cmd}': {e}")


import uuid

def new_id() -> str:
    return str(uuid.uuid4())[:8]
