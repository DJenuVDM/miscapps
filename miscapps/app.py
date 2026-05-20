"""MiscApps GTK4 Application."""

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, GLib

import os
from pathlib import Path


class MiscAppsApplication(Gtk.Application):

    def __init__(self):
        super().__init__(
            application_id="io.github.miscapps",
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self._window = None
        self.connect("activate", self._on_activate)

    def _on_activate(self, app):
        from .window import MiscAppsWindow

        if self._window:
            self._window.present()
            return

        # Load CSS
        css_provider = Gtk.CssProvider()
        css_file = Path(__file__).parent / "style.css"
        css_provider.load_from_path(str(css_file))
        Gtk.StyleContext.add_provider_for_display(
            self._window.get_display() if self._window else self._get_display(),
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        self._window = MiscAppsWindow(application=self)

        # Apply CSS after window is created so display is available
        css_provider2 = Gtk.CssProvider()
        css_provider2.load_from_path(str(css_file))
        Gtk.StyleContext.add_provider_for_display(
            self._window.get_display(),
            css_provider2,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        self._window.present()

    def _get_display(self):
        return None
