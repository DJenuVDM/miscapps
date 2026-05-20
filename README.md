# MiscApps

A personal miscellaneous app launcher for Linux. Keep all your one-off, unusual,
or rarely-launched apps in one place — with descriptions, GitHub links, and one-click launching.

Built with Python + GTK4.

---

## Features

- **Browse & search** your installed desktop apps when adding
- **Custom description** and **GitHub link** per app
- **One-click launch** via the app's Exec command
- **Full-screen detail view** for each app
- **Filter** your saved apps by name or description
- Data stored in `~/.local/share/miscapps/apps.json`

---

## Requirements

| Package | Ubuntu/Debian | Fedora | Arch |
|---|---|---|---|
| PyGObject | `python3-gi python3-gi-cairo` | `python3-gobject` | `python-gobject` |
| GTK4 bindings | `gir1.2-gtk-4.0` | `gtk4` | `gtk4` |

**Ubuntu/Debian (most common):**
```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0
```

**Fedora:**
```bash
sudo dnf install python3-gobject gtk4
```

**Arch:**
```bash
sudo pacman -S python-gobject gtk4
```

---

## Install

```bash
# Per-user install (recommended, no sudo needed)
bash install.sh

# System-wide install
sudo bash install.sh --system
```

Then run:
```bash
miscapps
```

Or open **MiscApps** from your application menu / launcher (e.g. GNOME Activities, KDE launcher, Rofi).

---

## Uninstall

```bash
bash install.sh --uninstall
```

Your saved apps data is kept at `~/.local/share/miscapps/apps.json`.
Delete that file/folder to remove all data too.

---

## Usage

### Adding an app
1. Click **+ Add App**
2. Search for an installed app in the top search box — selecting one auto-fills the name, exec command, and description
3. Or fill in the fields manually
4. Add a GitHub URL if the app has one
5. Click **Save App**

### Opening an app
- Click any card in the grid to open its detail view
- Hit **▶ Run** to launch it
- Hit **⎋ GitHub** to open its repository in your browser

### Editing / removing
- Open the detail view and use **Edit** or **Delete**

---

## Data

Apps are stored as JSON:
```
~/.local/share/miscapps/apps.json
```

You can back this file up or sync it across machines.
