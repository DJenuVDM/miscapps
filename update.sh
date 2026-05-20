#!/usr/bin/env bash
# update.sh — Pull the latest MiscApps from GitHub and reinstall
# Usage: bash update.sh [--system] [--repo https://github.com/youruser/miscapps]

set -e

APP_NAME="miscapps"
REPO_URL="https://github.com/DJenuVDM/miscapps"
SYSTEM_INSTALL=false
TMPDIR_WORK="$(mktemp -d)"

for arg in "$@"; do
  case $arg in
    --system) SYSTEM_INSTALL=true ;;
    --repo=*) REPO_URL="${arg#--repo=}" ;;
  esac
done

if [ "$SYSTEM_INSTALL" = true ]; then
  LIB_DIR="/usr/local/lib/$APP_NAME"
  BIN_DIR="/usr/local/bin"
  DESKTOP_DIR="/usr/local/share/applications"
else
  LIB_DIR="$HOME/.local/lib/$APP_NAME"
  BIN_DIR="$HOME/.local/bin"
  DESKTOP_DIR="$HOME/.local/share/applications"
fi

cleanup() { rm -rf "$TMPDIR_WORK"; }
trap cleanup EXIT

echo "→ Checking dependencies…"
if ! command -v git &>/dev/null; then
  echo "ERROR: git is not installed. Install it with: sudo apt install git"
  exit 1
fi

if [ ! -d "$LIB_DIR" ]; then
  echo "ERROR: MiscApps doesn't appear to be installed at $LIB_DIR"
  echo "Run install.sh first."
  exit 1
fi

echo "→ Pulling latest from $REPO_URL …"
git clone --depth=1 "$REPO_URL" "$TMPDIR_WORK/miscapps"
echo "   ✓ Downloaded"

NEW_VERSION=$(cat "$TMPDIR_WORK/miscapps/miscapps/__init__.py" 2>/dev/null | grep __version__ | cut -d'"' -f2 || echo "unknown")
OLD_VERSION=$(cat "$LIB_DIR/miscapps/__init__.py" 2>/dev/null | grep __version__ | cut -d'"' -f2 || echo "unknown")
echo "   current: $OLD_VERSION  →  new: $NEW_VERSION"

if [ "$OLD_VERSION" = "$NEW_VERSION" ] && [ "$NEW_VERSION" != "unknown" ]; then
  echo ""
  echo "✓ Already up to date (v$OLD_VERSION). Nothing to do."
  exit 0
fi

echo "→ Installing update…"
BACKUP="$LIB_DIR.bak"
rm -rf "$BACKUP"
cp -r "$LIB_DIR" "$BACKUP"

rm -rf "$LIB_DIR/miscapps"
cp -r "$TMPDIR_WORK/miscapps/miscapps" "$LIB_DIR/"

# Refresh desktop entry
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

if command -v update-desktop-database &>/dev/null; then
  update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true
fi

rm -rf "$BACKUP"

echo ""
echo "✓ Updated MiscApps: $OLD_VERSION → $NEW_VERSION"
echo "  Your saved apps data was not touched."
echo ""