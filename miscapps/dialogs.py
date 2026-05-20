"""Add / Edit app dialog with desktop entry browser."""

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, GObject, Pango

from .db import MiscApp, DesktopEntry, scan_desktop_entries, new_id


class AddAppDialog(Gtk.Dialog):
    """Dialog for adding or editing a MiscApp. Includes live desktop entry search."""

    def __init__(self, parent, existing: MiscApp = None):
        super().__init__(transient_for=parent, modal=True)
        self.set_title("Add App" if existing is None else "Edit App")
        self.set_default_size(560, 600)
        self.existing = existing
        self._selected_entry: DesktopEntry | None = None
        self._build_ui()
        if existing:
            self._populate(existing)

    # ── Build ────────────────────────────────────────────────────

    def _build_ui(self):
        box = self.get_content_area()
        box.set_spacing(0)
        box.set_margin_top(0)
        box.set_margin_bottom(0)

        main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        box.append(main)

        # Header
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        header.set_margin_top(20)
        header.set_margin_bottom(16)
        header.set_margin_start(20)
        header.set_margin_end(20)

        title_lbl = Gtk.Label(label="Add App" if self.existing is None else "Edit App")
        title_lbl.add_css_class("dialog-title")
        title_lbl.set_halign(Gtk.Align.START)
        title_lbl.set_hexpand(True)
        header.append(title_lbl)
        main.append(header)

        # ── Desktop entry browser section ────────────────────────
        sep1 = Gtk.Separator()
        main.append(sep1)

        browser_lbl = Gtk.Label(label="SEARCH INSTALLED APPS")
        browser_lbl.add_css_class("field-label")
        browser_lbl.set_margin_top(14)
        browser_lbl.set_margin_start(20)
        browser_lbl.set_halign(Gtk.Align.START)
        main.append(browser_lbl)

        search_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        search_box.set_margin_top(6)
        search_box.set_margin_start(20)
        search_box.set_margin_end(20)
        self.desktop_search = Gtk.SearchEntry()
        self.desktop_search.set_placeholder_text("Search your installed apps…")
        self.desktop_search.set_hexpand(True)
        self.desktop_search.connect("search-changed", self._on_desktop_search)
        search_box.append(self.desktop_search)
        main.append(search_box)

        # Desktop entry list (scrollable, fixed height)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_min_content_height(160)
        scroll.set_max_content_height(160)
        scroll.set_margin_top(6)
        scroll.set_margin_start(20)
        scroll.set_margin_end(20)

        self.desktop_list = Gtk.ListBox()
        self.desktop_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.desktop_list.connect("row-activated", self._on_entry_selected)
        self.desktop_list.add_css_class("desktop-list")
        scroll.set_child(self.desktop_list)
        main.append(scroll)

        self._populate_desktop_list("")

        sep2 = Gtk.Separator()
        sep2.set_margin_top(14)
        main.append(sep2)

        # ── Manual fields ────────────────────────────────────────
        fields_lbl = Gtk.Label(label="OR FILL IN MANUALLY")
        fields_lbl.add_css_class("field-label")
        fields_lbl.set_margin_top(14)
        fields_lbl.set_margin_start(20)
        fields_lbl.set_halign(Gtk.Align.START)
        main.append(fields_lbl)

        fields_scroll = Gtk.ScrolledWindow()
        fields_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        fields_scroll.set_vexpand(True)

        fields = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        fields.set_margin_top(10)
        fields.set_margin_start(20)
        fields.set_margin_end(20)
        fields.set_margin_bottom(16)

        self.f_name = self._field(fields, "APP NAME *", "e.g. Obsidian")
        self.f_exec = self._field(fields, "EXEC COMMAND *", "e.g. obsidian or /usr/bin/obsidian")
        self.f_desc = self._field_multiline(fields, "DESCRIPTION", "What does this app do?")
        self.f_github = self._field(fields, "GITHUB URL (optional)", "https://github.com/user/repo")

        fields_scroll.set_child(fields)
        main.append(fields_scroll)

        # ── Action buttons ───────────────────────────────────────
        sep3 = Gtk.Separator()
        main.append(sep3)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_margin_top(14)
        btn_row.set_margin_bottom(16)
        btn_row.set_margin_start(20)
        btn_row.set_margin_end(20)
        btn_row.set_halign(Gtk.Align.END)

        cancel_btn = Gtk.Button(label="Cancel")
        cancel_btn.add_css_class("btn-secondary")
        cancel_btn.connect("clicked", lambda _: self.response(Gtk.ResponseType.CANCEL))
        btn_row.append(cancel_btn)

        save_btn = Gtk.Button(label="Save App")
        save_btn.add_css_class("btn-add")
        save_btn.connect("clicked", self._on_save)
        btn_row.append(save_btn)

        main.append(btn_row)

    def _field(self, parent, label_text, placeholder):
        lbl = Gtk.Label(label=label_text)
        lbl.add_css_class("field-label")
        lbl.set_halign(Gtk.Align.START)
        parent.append(lbl)

        entry = Gtk.Entry()
        entry.set_placeholder_text(placeholder)
        parent.append(entry)
        return entry

    def _field_multiline(self, parent, label_text, placeholder):
        lbl = Gtk.Label(label=label_text)
        lbl.add_css_class("field-label")
        lbl.set_halign(Gtk.Align.START)
        parent.append(lbl)

        tv = Gtk.TextView()
        tv.set_wrap_mode(Gtk.WrapMode.WORD)
        tv.set_size_request(-1, 80)
        tv.get_buffer().set_text("")

        frame = Gtk.Frame()
        frame.set_child(tv)
        parent.append(frame)
        return tv

    # ── Desktop entry list ───────────────────────────────────────

    def _populate_desktop_list(self, query: str):
        # Clear existing rows
        while True:
            row = self.desktop_list.get_row_at_index(0)
            if row is None:
                break
            self.desktop_list.remove(row)

        entries = scan_desktop_entries(query)
        if not entries:
            placeholder = Gtk.Label(label="No apps found.")
            placeholder.add_css_class("desktop-row-comment")
            placeholder.set_margin_top(12)
            placeholder.set_margin_bottom(12)
            self.desktop_list.append(placeholder)
            return

        for entry in entries:
            row = Gtk.ListBoxRow()
            row._entry = entry

            vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            vbox.add_css_class("desktop-row")
            vbox.set_margin_top(2)
            vbox.set_margin_bottom(2)
            vbox.set_margin_start(4)
            vbox.set_margin_end(4)

            name = Gtk.Label(label=entry.name)
            name.add_css_class("desktop-row-name")
            name.set_halign(Gtk.Align.START)
            name.set_ellipsize(Pango.EllipsizeMode.END)
            vbox.append(name)

            if entry.comment:
                comment = Gtk.Label(label=entry.comment)
                comment.add_css_class("desktop-row-comment")
                comment.set_halign(Gtk.Align.START)
                comment.set_ellipsize(Pango.EllipsizeMode.END)
                vbox.append(comment)

            row.set_child(vbox)
            self.desktop_list.append(row)

    def _on_desktop_search(self, widget):
        self._populate_desktop_list(widget.get_text())

    def _on_entry_selected(self, listbox, row):
        if not hasattr(row, "_entry"):
            return
        entry: DesktopEntry = row._entry
        self.f_name.set_text(entry.name)
        self.f_exec.set_text(entry.clean_exec())
        self.f_desc.get_buffer().set_text(entry.comment or "")
        self._selected_entry = entry

    # ── Populate for edit ────────────────────────────────────────

    def _populate(self, app: MiscApp):
        self.f_name.set_text(app.name)
        self.f_exec.set_text(app.exec_cmd)
        self.f_desc.get_buffer().set_text(app.description)
        self.f_github.set_text(app.github)

    # ── Save ─────────────────────────────────────────────────────

    def _on_save(self, _):
        name = self.f_name.get_text().strip()
        exec_cmd = self.f_exec.get_text().strip()

        if not name or not exec_cmd:
            dlg = Gtk.AlertDialog()
            dlg.set_message("Name and Exec Command are required.")
            dlg.show(self)
            return

        buf = self.f_desc.get_buffer()
        desc = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False)
        github = self.f_github.get_text().strip()
        icon_name = ""
        desktop_file = ""
        categories = ""

        if self._selected_entry:
            icon_name = self._selected_entry.icon
            desktop_file = self._selected_entry.path
            categories = self._selected_entry.categories

        if self.existing:
            self.result_app = MiscApp(
                id=self.existing.id,
                name=name,
                exec_cmd=exec_cmd,
                description=desc,
                github=github,
                icon_name=icon_name or self.existing.icon_name,
                desktop_file=desktop_file or self.existing.desktop_file,
                categories=categories or self.existing.categories,
            )
        else:
            self.result_app = MiscApp(
                id=new_id(),
                name=name,
                exec_cmd=exec_cmd,
                description=desc,
                github=github,
                icon_name=icon_name,
                desktop_file=desktop_file,
                categories=categories,
            )

        self.response(Gtk.ResponseType.OK)
