"""Main application window for MiscApps."""

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, Gio, Pango

from .db import MiscApp, load_db, save_db, launch_app
from .dialogs import AddAppDialog


ICON_SYMBOLS = ["◈", "⬡", "⬢", "◉", "◎", "◆", "▸", "⊕", "⊗", "⊙", "⋯"]


def _pick_symbol(app: MiscApp) -> str:
    """Deterministic symbol pick from name hash."""
    h = sum(ord(c) for c in app.name)
    return ICON_SYMBOLS[h % len(ICON_SYMBOLS)]


class MiscAppsWindow(Gtk.ApplicationWindow):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.set_title("MiscApps")
        self.set_default_size(820, 580)
        self._apps: list[MiscApp] = []
        self._current_app: MiscApp | None = None
        self._search_text = ""
        self._build_ui()
        self._load()

    # ── UI Construction ──────────────────────────────────────────

    def _build_ui(self):
        # Root stack: list vs detail
        self._stack = Gtk.Stack()
        self._stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        self._stack.set_transition_duration(180)
        self.set_child(self._stack)

        self._build_list_page()
        self._build_detail_page()

        self._stack.set_visible_child_name("list")

    # ── List page ────────────────────────────────────────────────

    def _build_list_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        # Title bar
        titlebar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        titlebar.add_css_class("titlebar-box")
        titlebar.set_margin_start(0)

        title_lbl = Gtk.Label(label="MISCAPPS")
        title_lbl.add_css_class("app-title")
        title_lbl.set_hexpand(True)
        title_lbl.set_halign(Gtk.Align.START)
        titlebar.append(title_lbl)

        add_btn = Gtk.Button(label="+ Add App")
        add_btn.add_css_class("btn-add")
        add_btn.connect("clicked", self._on_add)
        titlebar.append(add_btn)
        page.append(titlebar)

        # Search bar
        search_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        search_row.add_css_class("search-bar")

        self._search_entry = Gtk.SearchEntry()
        self._search_entry.set_placeholder_text("Filter your apps…")
        self._search_entry.set_hexpand(True)
        self._search_entry.connect("search-changed", self._on_search)
        search_row.append(self._search_entry)
        page.append(search_row)

        # Content: grid + empty state in a stack
        self._content_stack = Gtk.Stack()

        # Empty state
        empty = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        empty.set_valign(Gtk.Align.CENTER)
        empty.set_halign(Gtk.Align.CENTER)
        empty.set_vexpand(True)

        empty_icon = Gtk.Label(label="⬡")
        empty_icon.add_css_class("empty-icon")
        empty.append(empty_icon)

        empty_lbl = Gtk.Label(label="No apps yet.")
        empty_lbl.add_css_class("empty-label")
        empty.append(empty_lbl)

        empty_sub = Gtk.Label(label='Click "+ Add App" to get started.')
        empty_sub.add_css_class("empty-sub")
        empty.append(empty_sub)

        self._content_stack.add_named(empty, "empty")

        # Grid
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)

        self._grid = Gtk.FlowBox()
        self._grid.set_homogeneous(True)
        self._grid.set_min_children_per_line(2)
        self._grid.set_max_children_per_line(5)
        self._grid.set_column_spacing(0)
        self._grid.set_row_spacing(0)
        self._grid.set_selection_mode(Gtk.SelectionMode.NONE)
        self._grid.add_css_class("grid-area")
        scroll.set_child(self._grid)
        self._content_stack.add_named(scroll, "grid")

        page.append(self._content_stack)
        self._stack.add_named(page, "list")

    # ── Detail page ──────────────────────────────────────────────

    def _build_detail_page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        # Header
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        header.add_css_class("detail-header")

        back_btn = Gtk.Button(label="← Back")
        back_btn.add_css_class("btn-secondary")
        back_btn.connect("clicked", self._go_list)
        header.append(back_btn)

        self._detail_icon_lbl = Gtk.Label(label="◈")
        self._detail_icon_lbl.set_markup('<span font="28">◈</span>')
        header.append(self._detail_icon_lbl)

        name_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        name_col.set_hexpand(True)
        self._detail_name = Gtk.Label(label="")
        self._detail_name.add_css_class("detail-name")
        self._detail_name.set_halign(Gtk.Align.START)
        self._detail_name.set_ellipsize(Pango.EllipsizeMode.END)
        name_col.append(self._detail_name)

        self._detail_cmd_lbl = Gtk.Label(label="")
        self._detail_cmd_lbl.add_css_class("detail-cmd-label")
        self._detail_cmd_lbl.set_halign(Gtk.Align.START)
        self._detail_cmd_lbl.set_ellipsize(Pango.EllipsizeMode.END)
        name_col.append(self._detail_cmd_lbl)
        header.append(name_col)

        # Action buttons
        action_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)

        self._edit_btn = Gtk.Button(label="Edit")
        self._edit_btn.add_css_class("btn-ghost")
        self._edit_btn.connect("clicked", self._on_edit)
        action_row.append(self._edit_btn)

        self._del_btn = Gtk.Button(label="Delete")
        self._del_btn.add_css_class("btn-danger")
        self._del_btn.connect("clicked", self._on_delete)
        action_row.append(self._del_btn)

        self._gh_btn = Gtk.Button(label="⎋ GitHub")
        self._gh_btn.add_css_class("btn-secondary")
        self._gh_btn.connect("clicked", self._on_github)
        action_row.append(self._gh_btn)

        self._run_btn = Gtk.Button(label="▶  Run")
        self._run_btn.add_css_class("btn-run")
        self._run_btn.connect("clicked", self._on_run)
        action_row.append(self._run_btn)

        header.append(action_row)
        page.append(header)

        # Body
        body_scroll = Gtk.ScrolledWindow()
        body_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        body_scroll.set_vexpand(True)

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        body.add_css_class("detail-body")
        body.set_vexpand(True)

        # Description section
        desc_lbl = Gtk.Label(label="DESCRIPTION")
        desc_lbl.add_css_class("section-label")
        desc_lbl.set_halign(Gtk.Align.START)
        body.append(desc_lbl)

        self._detail_desc = Gtk.Label(label="")
        self._detail_desc.add_css_class("desc-box")
        self._detail_desc.set_halign(Gtk.Align.FILL)
        self._detail_desc.set_wrap(True)
        self._detail_desc.set_wrap_mode(Pango.WrapMode.WORD)
        self._detail_desc.set_xalign(0)
        body.append(self._detail_desc)

        # Meta grid
        meta_lbl = Gtk.Label(label="DETAILS")
        meta_lbl.add_css_class("section-label")
        meta_lbl.set_halign(Gtk.Align.START)
        body.append(meta_lbl)

        meta_grid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        meta_grid.set_homogeneous(True)

        # Exec meta card
        exec_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        exec_card.add_css_class("meta-card")
        exec_card.set_hexpand(True)
        el = Gtk.Label(label="EXEC COMMAND")
        el.add_css_class("meta-label")
        el.set_halign(Gtk.Align.START)
        exec_card.append(el)
        self._meta_exec = Gtk.Label(label="")
        self._meta_exec.add_css_class("meta-value")
        self._meta_exec.set_halign(Gtk.Align.START)
        self._meta_exec.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        exec_card.append(self._meta_exec)
        meta_grid.append(exec_card)

        # GitHub meta card
        gh_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        gh_card.add_css_class("meta-card")
        gh_card.set_hexpand(True)
        gl = Gtk.Label(label="GITHUB")
        gl.add_css_class("meta-label")
        gl.set_halign(Gtk.Align.START)
        gh_card.append(gl)
        self._meta_gh = Gtk.Label(label="—")
        self._meta_gh.add_css_class("meta-value")
        self._meta_gh.set_halign(Gtk.Align.START)
        self._meta_gh.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        gh_card.append(self._meta_gh)
        meta_grid.append(gh_card)

        # Desktop file meta card
        df_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        df_card.add_css_class("meta-card")
        df_card.set_hexpand(True)
        dl = Gtk.Label(label="DESKTOP FILE")
        dl.add_css_class("meta-label")
        dl.set_halign(Gtk.Align.START)
        df_card.append(dl)
        self._meta_df = Gtk.Label(label="—")
        self._meta_df.add_css_class("meta-value")
        self._meta_df.set_halign(Gtk.Align.START)
        self._meta_df.set_ellipsize(Pango.EllipsizeMode.MIDDLE)
        df_card.append(self._meta_df)
        meta_grid.append(df_card)

        body.append(meta_grid)
        body_scroll.set_child(body)
        page.append(body_scroll)

        self._stack.add_named(page, "detail")

    # ── Data ─────────────────────────────────────────────────────

    def _load(self):
        self._apps = load_db()
        self._refresh_grid()

    def _save(self):
        save_db(self._apps)

    # ── Grid rendering ───────────────────────────────────────────

    def _refresh_grid(self):
        # Clear
        while True:
            child = self._grid.get_child_at_index(0)
            if child is None:
                break
            self._grid.remove(child)

        query = self._search_text.lower()
        visible = [a for a in self._apps if not query or
                   query in a.name.lower() or query in a.description.lower()]

        if not visible:
            self._content_stack.set_visible_child_name("empty")
            return

        self._content_stack.set_visible_child_name("grid")

        for app in visible:
            card = self._make_card(app)
            self._grid.append(card)

    def _make_card(self, app: MiscApp) -> Gtk.Widget:
        symbol = _pick_symbol(app)

        btn = Gtk.Button()
        btn.add_css_class("app-card")
        btn.connect("clicked", lambda _, a=app: self._open_detail(a))

        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        vbox.set_margin_top(4)
        vbox.set_margin_bottom(4)

        icon_lbl = Gtk.Label()
        icon_lbl.set_markup(f'<span font="24" color="#c8f562">{symbol}</span>')
        icon_lbl.set_halign(Gtk.Align.START)
        vbox.append(icon_lbl)

        name_lbl = Gtk.Label(label=app.name)
        name_lbl.add_css_class("card-name")
        name_lbl.set_halign(Gtk.Align.START)
        name_lbl.set_ellipsize(Pango.EllipsizeMode.END)
        vbox.append(name_lbl)

        cmd_lbl = Gtk.Label(label=app.exec_cmd)
        cmd_lbl.add_css_class("card-cmd")
        cmd_lbl.set_halign(Gtk.Align.START)
        cmd_lbl.set_ellipsize(Pango.EllipsizeMode.END)
        cmd_lbl.set_max_width_chars(20)
        vbox.append(cmd_lbl)

        btn.set_child(vbox)
        return btn

    # ── Detail view ──────────────────────────────────────────────

    def _open_detail(self, app: MiscApp):
        self._current_app = app
        symbol = _pick_symbol(app)

        self._detail_icon_lbl.set_markup(f'<span font="32">{symbol}</span>')
        self._detail_name.set_text(app.name)
        self._detail_cmd_lbl.set_text(app.exec_cmd)
        self._detail_desc.set_text(app.description or "No description provided.")
        self._meta_exec.set_text(app.exec_cmd or "—")
        self._meta_gh.set_text(app.github or "—")
        self._meta_df.set_text(app.desktop_file or "—")

        self._gh_btn.set_visible(bool(app.github))
        self._stack.set_visible_child_name("detail")

    def _go_list(self, *_):
        self._current_app = None
        self._stack.set_visible_child_name("list")

    # ── Actions ──────────────────────────────────────────────────

    def _on_add(self, _):
        dlg = AddAppDialog(self)
        dlg.connect("response", self._on_add_response)
        dlg.present()

    def _on_add_response(self, dlg, response):
        if response == Gtk.ResponseType.OK and hasattr(dlg, "result_app"):
            self._apps.append(dlg.result_app)
            self._save()
            self._refresh_grid()
        dlg.destroy()

    def _on_edit(self, _):
        if not self._current_app:
            return
        dlg = AddAppDialog(self, existing=self._current_app)
        dlg.connect("response", self._on_edit_response)
        dlg.present()

    def _on_edit_response(self, dlg, response):
        if response == Gtk.ResponseType.OK and hasattr(dlg, "result_app"):
            updated = dlg.result_app
            for i, a in enumerate(self._apps):
                if a.id == updated.id:
                    self._apps[i] = updated
                    break
            self._save()
            self._refresh_grid()
            self._open_detail(updated)
        dlg.destroy()

    def _on_delete(self, _):
        if not self._current_app:
            return
        app = self._current_app

        alert = Gtk.AlertDialog()
        alert.set_message(f"Remove '{app.name}'?")
        alert.set_detail("This will remove it from MiscApps. The app itself won't be uninstalled.")
        alert.set_buttons(["Cancel", "Remove"])
        alert.set_default_button(0)
        alert.set_cancel_button(0)
        alert.choose(self, None, self._on_delete_response)

    def _on_delete_response(self, alert, result):
        try:
            idx = alert.choose_finish(result)
        except Exception:
            return
        if idx == 1 and self._current_app:
            self._apps = [a for a in self._apps if a.id != self._current_app.id]
            self._save()
            self._refresh_grid()
            self._go_list()

    def _on_github(self, _):
        if self._current_app and self._current_app.github:
            Gtk.show_uri(self, self._current_app.github, Gdk.CURRENT_TIME)

    def _on_run(self, _):
        if not self._current_app:
            return
        try:
            launch_app(self._current_app)
        except RuntimeError as e:
            alert = Gtk.AlertDialog()
            alert.set_message("Launch failed")
            alert.set_detail(str(e))
            alert.show(self)

    def _on_search(self, entry):
        self._search_text = entry.get_text()
        self._refresh_grid()
