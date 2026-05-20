#!/usr/bin/env bash
# install.sh — Install MiscApps on your Linux system
# Run with: bash install.sh
# No sudo needed for per-user install (default). Use --system for /usr/local install.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_NAME="miscapps"
SYSTEM_INSTALL=false

# Parse args
for arg in "$@"; do
  case $arg in
    --system) SYSTEM_INSTALL=true ;;
    --uninstall) UNINSTALL=true ;;
  esac
done

# ── Dependency check ──────────────────────────────────────────────
echo "→ Checking dependencies…"

if ! python3 -c "import gi" 2>/dev/null; then
  echo ""
  echo "ERROR: PyGObject (python3-gi) is not installed."
  echo "Install it with one of:"
  echo "  Ubuntu/Debian:  sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-4.0"
  echo "  Fedora:         sudo dnf install python3-gobject gtk4"
  echo "  Arch:           sudo pacman -S python-gobject gtk4"
  echo ""
  exit 1
fi

if ! python3 -c "import gi; gi.require_version('Gtk','4.0'); from gi.repository import Gtk" 2>/dev/null; then
  echo ""
  echo "ERROR: GTK4 Python bindings not found."
  echo "Install with:"
  echo "  Ubuntu/Debian:  sudo apt install gir1.2-gtk-4.0"
  echo "  Fedora:         sudo dnf install gtk4"
  echo "  Arch:           sudo pacman -S gtk4"
  echo ""
  exit 1
fi

echo "   ✓ Python3 + PyGObject + GTK4 found"

# ── Paths ─────────────────────────────────────────────────────────
if [ "$SYSTEM_INSTALL" = true ]; then
  LIB_DIR="/usr/local/lib/$APP_NAME"
  BIN_DIR="/usr/local/bin"
  DESKTOP_DIR="/usr/local/share/applications"
  ICON_DIR="/usr/local/share/icons/hicolor/scalable/apps"
  INSTALL_TYPE="system"
else
  LIB_DIR="$HOME/.local/lib/$APP_NAME"
  BIN_DIR="$HOME/.local/bin"
  DESKTOP_DIR="$HOME/.local/share/applications"
  ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
  INSTALL_TYPE="user"
fi

# ── Uninstall ─────────────────────────────────────────────────────
if [ "$UNINSTALL" = true ]; then
  echo "→ Uninstalling MiscApps ($INSTALL_TYPE)…"
  rm -rf "$LIB_DIR"
  rm -f "$BIN_DIR/$APP_NAME"
  rm -f "$DESKTOP_DIR/io.github.$APP_NAME.desktop"
  echo "   ✓ Uninstalled. Your saved apps data is kept at:"
  echo "     ~/.local/share/miscapps/apps.json"
  echo "   Delete that folder to remove all data."
  exit 0
fi

# ── Install ───────────────────────────────────────────────────────
echo "→ Installing MiscApps ($INSTALL_TYPE install)…"

# Copy package
mkdir -p "$LIB_DIR"
cp -r "$SCRIPT_DIR/miscapps" "$LIB_DIR/"
echo "   ✓ Copied package to $LIB_DIR"

# Create launcher script
mkdir -p "$BIN_DIR"
cat > "$BIN_DIR/$APP_NAME" << LAUNCHER
#!/usr/bin/env bash
exec python3 -m miscapps "\$@"
LAUNCHER

# Fix the Python path in the launcher
cat > "$BIN_DIR/$APP_NAME" << LAUNCHER
#!/usr/bin/env bash
export PYTHONPATH="$LIB_DIR:\$PYTHONPATH"
exec python3 -m miscapps "\$@"
LAUNCHER

chmod +x "$BIN_DIR/$APP_NAME"
echo "   ✓ Created launcher at $BIN_DIR/$APP_NAME"

# Desktop entry
mkdir -p "$DESKTOP_DIR"
cat > "$DESKTOP_DIR/io.github.miscapps.desktop" << DESKTOP
[Desktop Entry]
Type=Application
Name=MiscApps
Comment=Personal miscellaneous app launcher
Exec=$BIN_DIR/miscapps
Icon=utilities-terminal
Categories=Utility;
Terminal=false
StartupNotify=true
DESKTOP
echo "   ✓ Installed desktop entry"

# Update desktop database
if command -v update-desktop-database &>/dev/null; then
  update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true
fi

# ── PATH reminder ─────────────────────────────────────────────────
echo ""
echo "✓ MiscApps installed successfully!"
echo ""

if [ "$INSTALL_TYPE" = "user" ]; then
  if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
    echo "⚠  Add ~/.local/bin to your PATH if it isn't already:"
    echo "   echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ~/.bashrc"
    echo "   source ~/.bashrc"
    echo ""
  fi
fi

echo "Run it:"
echo "  $APP_NAME"
echo ""
echo "Or find 'MiscApps' in your application menu / launcher."
echo ""
echo "To uninstall: bash install.sh --uninstall"
