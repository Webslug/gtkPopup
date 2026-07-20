#!/usr/bin/env python3
"""Reusable GTK3 popup sandbox with a modular nursery theme.

Examples:
    python3 index.py
    python3 index.py --width 520 --height 360 --position top-right
    python3 index.py width=520 height=360 position=center:bottom-right
    python3 index.py src=notice.html
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cairo
import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("JavaScriptCore", "4.0")
gi.require_version("WebKit2", "4.0")
from gi.repository import Gdk, GLib, Gtk, JavaScriptCore, WebKit2


PROJECT_DIR = Path(__file__).resolve().parent
CSS_DIR = PROJECT_DIR / "css"
HTML_DIR = PROJECT_DIR / "html"
JS_DIR = PROJECT_DIR / "js"

DEFAULT_WIDTH = 800
DEFAULT_HEIGHT = 600
DEFAULT_POSITION = "center"
DEFAULT_THEME = "template"
WINDOW_INSET = 4
PANEL_CORNER_RADIUS = 20
INNER_CONTAINER_CORNER_RADIUS = 10
ENABLE_SOURCE_REFRESH = True
SOURCE_REFRESH_SECONDS = 30
ENABLE_WINDOW_DRAG = True
WINDOW_DRAG_EDGE_RATIO = 0.05
ON_TOP = False
NO_CLOSE = False
AUTO_CLOSE_AFTER_SECONDS: int | None = None
HTML_EVENT_HANDLER_NAME = "gtkPopup"
ENABLE_RUNTIME_THEME_SWITCHING = True
ENABLE_NAVIGATION_BAR = False
HTML_CSS_ASSETS = (
    CSS_DIR / "bootstrap.min.css",
    CSS_DIR / "template" / "alert.css",
    CSS_DIR / "template" / "tabs.css",
    CSS_DIR / "template" / "navmenu.css",
    CSS_DIR / "template" / "textarea.css",
    CSS_DIR / "template" / "icons.css",
    CSS_DIR / "template" / "modal.css",
    CSS_DIR / "icons" / "bootstrap-icons.css",
)
HTML_JS_ASSETS = (
    JS_DIR / "bootstrap.bundle.min.js",
    JS_DIR / "popup-events.js",
)
THEME_PALETTES = {
    "template": {"top": (0.98, 0.98, 0.985), "middle": (0.88, 0.90, 0.92), "bottom": (0.73, 0.76, 0.79), "bevel": (0.52, 0.56, 0.61)},
    "pink": {"top": (1.0, 0.96, 0.985), "middle": (1.0, 0.87, 0.94), "bottom": (1.0, 0.77, 0.88), "bevel": (0.88, 0.43, 0.66)},
    "aero": {"top": (0.94, 0.99, 1.0), "middle": (0.66, 0.88, 1.0), "bottom": (0.34, 0.67, 0.88), "bevel": (0.18, 0.48, 0.69)},
    "terminal": {"top": (0.04, 0.10, 0.06), "middle": (0.03, 0.18, 0.09), "bottom": (0.01, 0.05, 0.025), "bevel": (0.14, 0.68, 0.31)},
}
ACTIVE_THEME_NAME = DEFAULT_THEME
POSITION_CHOICES = (
    "center",
    "top-left",
    "top-right",
    "bottom-left",
    "bottom-right",
)


def parse_arguments() -> argparse.Namespace:
    """Accept normal flags and compact key=value launch arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width", type=int, default=DEFAULT_WIDTH)
    parser.add_argument("--height", type=int, default=DEFAULT_HEIGHT)
    parser.add_argument("--position", default=DEFAULT_POSITION)
    parser.add_argument("--src", default=None, metavar="FILE", help="HTML file in html/")
    parser.add_argument("--theme", default=DEFAULT_THEME, help="Theme directory under css/")
    parser.add_argument("geometry", nargs="*", help=argparse.SUPPRESS)
    args = parser.parse_args()

    for item in args.geometry:
        if "=" not in item:
            parser.error(f"Unknown argument: {item}")
        key, value = item.split("=", 1)
        if key == "width":
            args.width = int(value)
        elif key == "height":
            args.height = int(value)
        elif key == "position":
            args.position = value
        elif key == "src":
            args.src = value
        elif key == "theme":
            args.theme = value
        else:
            parser.error(f"Unknown geometry key: {key}")

    if args.width < 160 or args.height < 120:
        parser.error("width and height must be at least 160 x 120")
    if args.position not in POSITION_CHOICES:
        parser.error(f"position must be one of: {', '.join(POSITION_CHOICES)}")
    if args.src is not None:
        args.src = resolve_html_source(args.src, parser)
    args.theme = resolve_theme(args.theme, parser)
    return args


def resolve_theme(theme_name: str, parser: argparse.ArgumentParser | None = None) -> str:
    """Accept only local packs with GTK and browser stylesheets."""
    theme_path = CSS_DIR / theme_name
    valid = (
        theme_name.isidentifier()
        and theme_path.is_dir()
        and (theme_path / "index.css").is_file()
        and (theme_path / "html.css").is_file()
    )
    if valid:
        return theme_name
    message = f"Unknown or incomplete theme: {theme_name}"
    if parser is not None:
        parser.error(message)
    raise ValueError(message)


def html_asset_tags(theme_name: str) -> tuple[str, str]:
    """Return approved local CSS and JavaScript tags for an HTML popup document."""
    css_assets = (
        HTML_CSS_ASSETS[0],
        CSS_DIR / theme_name / "html.css",
        CSS_DIR / theme_name / "accordion.css",
        *HTML_CSS_ASSETS[1:],
    )
    for asset in (*css_assets, *HTML_JS_ASSETS):
        if not asset.is_file():
            raise RuntimeError(f"Required local HTML asset is missing: {asset}")
    css_tags = "\n  ".join(
        f'<link rel="stylesheet" href="{asset.as_uri()}">' for asset in css_assets
    )
    js_tags = "\n  ".join(
        f'<script src="{asset.as_uri()}" defer></script>' for asset in HTML_JS_ASSETS
    )
    return css_tags, js_tags


def resolve_html_source(source_name: str, parser: argparse.ArgumentParser) -> Path:
    """Return a real HTML file strictly contained within this project's html directory."""
    html_root = HTML_DIR.resolve()
    source_path = (html_root / source_name).resolve()
    try:
        source_path.relative_to(html_root)
    except ValueError:
        parser.error("src must point inside the project's html directory")
    if source_path.suffix.lower() not in {".html", ".htm"}:
        parser.error("src must name an .html or .htm file")
    if not source_path.is_file():
        parser.error(f"HTML source not found: {source_path}")
    return source_path


ACTIVE_GTK_THEME_PROVIDER: Gtk.CssProvider | None = None


def load_stylesheet(theme_name: str) -> None:
    """Replace the GTK provider with the selected local theme pack."""
    global ACTIVE_GTK_THEME_PROVIDER, ACTIVE_THEME_NAME
    provider = Gtk.CssProvider()
    theme_css = CSS_DIR / theme_name / "index.css"
    try:
        provider.load_from_path(str(theme_css))
    except Exception as error:
        raise RuntimeError(f"Unable to load theme stylesheet: {theme_css}") from error

    screen = Gdk.Screen.get_default()
    if screen is None:
        raise RuntimeError("No graphical GTK3 display is available in this session.")
    if ACTIVE_GTK_THEME_PROVIDER is not None:
        Gtk.StyleContext.remove_provider_for_screen(screen, ACTIVE_GTK_THEME_PROVIDER)
    Gtk.StyleContext.add_provider_for_screen(
        screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )
    ACTIVE_GTK_THEME_PROVIDER = provider
    ACTIVE_THEME_NAME = theme_name


def rounded_rectangle(context: cairo.Context, x: float, y: float, width: float,
                      height: float, radius: float) -> None:
    """Add a rounded rectangle path to a Cairo drawing context."""
    context.arc(x + radius, y + radius, radius, 3.14159, 4.71239)
    context.arc(x + width - radius, y + radius, radius, 4.71239, 0)
    context.arc(x + width - radius, y + height - radius, radius, 0, 1.5708)
    context.arc(x + radius, y + height - radius, radius, 1.5708, 3.14159)
    context.close_path()


def draw_popup_background(widget: Gtk.Widget, context: cairo.Context) -> bool:
    """Paint the shallow-cornered panel over an otherwise transparent RGBA window."""
    allocation = widget.get_allocation()
    width, height = allocation.width, allocation.height
    margin, radius = WINDOW_INSET, PANEL_CORNER_RADIUS

    context.set_operator(cairo.OPERATOR_SOURCE)
    context.set_source_rgba(0, 0, 0, 0)
    context.paint()
    context.set_operator(cairo.OPERATOR_OVER)

    background = cairo.LinearGradient(0, margin, 0, height - margin)
    palette = THEME_PALETTES[ACTIVE_THEME_NAME]
    background.add_color_stop_rgb(0.0, *palette["top"])
    background.add_color_stop_rgb(0.52, *palette["middle"])
    background.add_color_stop_rgb(1.0, *palette["bottom"])
    context.set_source(background)
    rounded_rectangle(context, margin, margin, width - 2 * margin, height - 2 * margin, radius)
    context.fill()

    highlight = cairo.LinearGradient(0, margin, 0, height * 0.45)
    highlight.add_color_stop_rgba(0.0, 1, 1, 1, 0.70)
    highlight.add_color_stop_rgba(1.0, 1, 1, 1, 0.0)
    context.set_source(highlight)
    rounded_rectangle(context, margin + 1, margin + 1, width - 2 * margin - 2,
                      (height - 2 * margin) * 0.48, max(1, radius - 1))
    context.fill()

    # A diagonal highlight-to-theme-colour stroke gives the panel a restrained bevel.
    bevel = cairo.LinearGradient(margin, margin, width - margin, height - margin)
    bevel.add_color_stop_rgba(0.0, 1, 1, 1, 0.95)
    bevel.add_color_stop_rgba(0.45, 1, 0.88, 0.94, 0.76)
    bevel.add_color_stop_rgba(1.0, *palette["bevel"], 0.82)
    context.set_line_width(2)
    context.set_source(bevel)
    rounded_rectangle(context, margin, margin, width - 2 * margin, height - 2 * margin, radius)
    context.stroke()
    return False


def apply_window_shape(window: Gtk.Window, _allocation: Gtk.Allocation | None = None) -> None:
    """Clip the window to its panel so X11 desktops without a compositor show no black corners.

    Alpha transparency needs a compositor.  A window shape is different: it removes
    the corner pixels from the X11 window itself, allowing the desktop below to show.
    """
    gdk_window = window.get_window()
    if gdk_window is None:
        return

    width, height = window.get_size()
    if width < 1 or height < 1:
        return

    mask = cairo.ImageSurface(cairo.FORMAT_A8, width, height)
    mask_context = cairo.Context(mask)
    mask_context.set_source_rgba(0, 0, 0, 0)
    mask_context.paint()
    mask_context.set_source_rgba(1, 1, 1, 1)
    rounded_rectangle(mask_context, WINDOW_INSET, WINDOW_INSET,
                      width - 2 * WINDOW_INSET, height - 2 * WINDOW_INSET,
                      PANEL_CORNER_RADIUS)
    mask_context.fill()
    region = Gdk.cairo_region_create_from_surface(mask)
    gdk_window.shape_combine_region(region, 0, 0)
    gdk_window.input_shape_combine_region(region, 0, 0)


def apply_widget_shape(widget: Gtk.Widget, corner_radius: int) -> None:
    """Clip a native child widget, such as WebKit, to rounded corners without compositing."""
    gdk_window = widget.get_window()
    if gdk_window is None:
        return

    allocation = widget.get_allocation()
    width, height = allocation.width, allocation.height
    if width < 1 or height < 1:
        return

    mask = cairo.ImageSurface(cairo.FORMAT_A8, width, height)
    mask_context = cairo.Context(mask)
    mask_context.set_operator(cairo.OPERATOR_SOURCE)
    mask_context.set_source_rgba(0, 0, 0, 0)
    mask_context.paint()
    mask_context.set_operator(cairo.OPERATOR_OVER)
    mask_context.set_source_rgba(1, 1, 1, 1)
    rounded_rectangle(mask_context, 0, 0, width, height, corner_radius)
    mask_context.fill()
    region = Gdk.cairo_region_create_from_surface(mask)
    gdk_window.shape_combine_region(region, 0, 0)
    gdk_window.input_shape_combine_region(region, 0, 0)


def begin_drag(widget: Gtk.Widget, event: Gdk.EventButton, window: Gtk.Window) -> bool:
    """Move the popup only when a percentage-based outer edge is left-dragged."""
    allocation = widget.get_allocation()
    horizontal_edge = allocation.width * WINDOW_DRAG_EDGE_RATIO
    vertical_edge = allocation.height * WINDOW_DRAG_EDGE_RATIO
    near_outer_edge = (
        event.x <= horizontal_edge
        or event.y <= vertical_edge
        or event.x >= allocation.width - horizontal_edge
        or event.y >= allocation.height - vertical_edge
    )
    if ENABLE_WINDOW_DRAG and near_outer_edge and event.button == Gdk.BUTTON_PRIMARY:
        window.begin_move_drag(event.button, int(event.x_root), int(event.y_root), event.time)
        return True
    return False


def make_button(label: str, style_class: str, callback) -> Gtk.Button:
    button = Gtk.Button(label=label)
    button.get_style_context().add_class("popup-button")
    button.get_style_context().add_class(style_class)
    button.connect("clicked", callback)
    return button


def prevent_user_close(_window: Gtk.Window, _event: Gdk.EventAny) -> bool:
    """Block window-manager close requests when the popup is lifecycle-controlled."""
    return NO_CLOSE


def close_popup(window: Gtk.Window) -> bool:
    """Close the popup from an approved event handler or optional expiry timer."""
    window.destroy()
    return False


def handle_html_event(window: Gtk.Window, event_name: str) -> None:
    """Map explicitly approved HTML events to GTK actions; never evaluate HTML input as code."""
    if event_name == "close":
        close_popup(window)
    else:
        print(f"index.py: ignored unknown HTML event: {event_name!r}", file=sys.stderr)


class LocalHtmlView:
    """Display and optionally refresh one local HTML file inside the popup."""

    def __init__(self, source_path: Path, popup_window: Gtk.Window, theme_name: str) -> None:
        self.source_path = source_path
        self.popup_window = popup_window
        self.theme_name = theme_name
        self.last_modified_ns: int | None = None
        settings = WebKit2.Settings()
        settings.set_enable_javascript(True)
        settings.set_enable_webgl(False)
        settings.set_enable_developer_extras(False)
        self.message_manager = WebKit2.UserContentManager()
        self.message_manager.register_script_message_handler(HTML_EVENT_HANDLER_NAME)
        self.message_manager.connect(
            f"script-message-received::{HTML_EVENT_HANDLER_NAME}",
            self.receive_html_event,
        )
        self.widget = WebKit2.WebView.new_with_user_content_manager(self.message_manager)
        self.widget.set_settings(settings)
        self.widget.set_name("local_html_view")
        self.widget.connect(
            "realize",
            lambda widget: apply_widget_shape(widget, INNER_CONTAINER_CORNER_RADIUS),
        )
        self.widget.connect(
            "size-allocate",
            lambda widget, _allocation: apply_widget_shape(widget, INNER_CONTAINER_CORNER_RADIUS),
        )
        self.widget.connect("decide-policy", self.reject_external_navigation)
        self.reload_if_changed(force=True)

    def receive_html_event(self, _manager, javascript_result: WebKit2.JavascriptResult) -> None:
        """Receive a string posted by trusted local template JavaScript."""
        value: JavaScriptCore.Value = javascript_result.get_js_value()
        if not value.is_string():
            print("index.py: ignored non-string HTML event", file=sys.stderr)
            return
        event_name = value.to_string()
        if event_name.startswith("theme:"):
            self.switch_theme(event_name.removeprefix("theme:"))
        else:
            handle_html_event(self.popup_window, event_name)

    def reload_if_changed(self, force: bool = False) -> bool:
        """Read the file again only after an on-disk edit; keep the last good view on error."""
        try:
            modified_ns = self.source_path.stat().st_mtime_ns
            if not force and modified_ns == self.last_modified_ns:
                return True
            html = self.source_path.read_text(encoding="utf-8")
        except OSError as error:
            print(f"index.py: cannot refresh {self.source_path}: {error}", file=sys.stderr)
            return True

        css_tags, js_tags = html_asset_tags(self.theme_name)
        html = html.replace("{{HTML_CSS_ASSETS}}", css_tags)
        html = html.replace("{{HTML_JS_ASSETS}}", js_tags)
        html = html.replace("{{NAVIGATION_BAR_HIDDEN}}", "" if ENABLE_NAVIGATION_BAR else "hidden")
        self.widget.load_html(html, self.source_path.parent.as_uri() + "/")
        self.last_modified_ns = modified_ns
        return True

    def switch_theme(self, theme_name: str) -> None:
        """Apply an approved theme immediately when runtime switching is enabled."""
        if not ENABLE_RUNTIME_THEME_SWITCHING:
            print("index.py: runtime theme switching is disabled", file=sys.stderr)
            return
        try:
            self.theme_name = resolve_theme(theme_name)
        except ValueError as error:
            print(f"index.py: {error}", file=sys.stderr)
            return
        load_stylesheet(self.theme_name)
        self.last_modified_ns = None
        self.reload_if_changed(force=True)
        child = self.popup_window.get_child()
        if child is not None:
            child.queue_draw()

    def reject_external_navigation(self, _view, decision, decision_type) -> bool:
        """Keep the embedded view a local document viewer rather than a browser."""
        if decision_type != WebKit2.PolicyDecisionType.NAVIGATION_ACTION:
            return False
        action = decision.get_navigation_action()
        request = action.get_request() if action is not None else None
        uri = request.get_uri() if request is not None else ""
        if uri.startswith(self.source_path.parent.as_uri() + "/"):
            return False
        decision.ignore()
        return True

    def enable_refresh_timer(self) -> None:
        if ENABLE_SOURCE_REFRESH:
            GLib.timeout_add_seconds(SOURCE_REFRESH_SECONDS, self.reload_if_changed)


def build_popup(width: int, height: int, position: str, source_path: Path | None = None,
                theme_name: str = DEFAULT_THEME) -> Gtk.Window:
    load_stylesheet(theme_name)

    window = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
    window.set_name("popup_window")
    window.set_title("GTK3 Nursery Popup Sandbox")
    window.set_default_size(width, height)
    window.set_size_request(width, height)
    window.set_resizable(True)
    window.set_decorated(False)
    window.set_app_paintable(True)
    window.set_position(Gtk.WindowPosition.CENTER)
    window.set_keep_above(ON_TOP)
    window.set_skip_taskbar_hint(NO_CLOSE)
    window.connect("destroy", Gtk.main_quit)
    window.connect("delete-event", prevent_user_close)

    if AUTO_CLOSE_AFTER_SECONDS is not None:
        if AUTO_CLOSE_AFTER_SECONDS <= 0:
            raise RuntimeError("AUTO_CLOSE_AFTER_SECONDS must be a positive integer or None.")
        GLib.timeout_add_seconds(AUTO_CLOSE_AFTER_SECONDS, close_popup, window)

    screen = window.get_screen()
    rgba_visual = screen.get_rgba_visual()
    if rgba_visual is not None:
        window.set_visual(rgba_visual)
    else:
        print("Warning: no RGBA visual; transparent corners may be unavailable.", file=sys.stderr)

    if position != "center":
        window.connect("realize", place_window, position)

    window.connect("realize", apply_window_shape)
    window.connect("size-allocate", apply_window_shape)

    canvas = Gtk.EventBox()
    canvas.set_name("popup_canvas")
    canvas.set_visible_window(False)
    canvas.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
    canvas.connect("draw", draw_popup_background)
    canvas.connect("button-press-event", begin_drag, window)
    window.add(canvas)

    content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
    content.set_name("popup_content")
    content.set_margin_top(40)
    content.set_margin_bottom(34)
    content.set_margin_start(42)
    content.set_margin_end(42)
    canvas.add(content)

    if source_path is not None:
        html_view = LocalHtmlView(source_path, window, theme_name)
        html_view.widget.set_hexpand(True)
        html_view.widget.set_vexpand(True)
        content.pack_start(html_view.widget, True, True, 0)
        html_view.enable_refresh_timer()
    else:
        title = Gtk.Label(label="A lovely little popup")
        title.set_name("popup_title")
        title.set_halign(Gtk.Align.CENTER)
        content.pack_start(title, False, False, 0)

        message = Gtk.Label(label="A reusable GTK3 surface for friendly messages, warnings, and transcripts.")
        message.set_name("popup_message")
        message.set_line_wrap(True)
        message.set_justify(Gtk.Justification.CENTER)
        message.set_halign(Gtk.Align.CENTER)
        content.pack_start(message, False, False, 10)

        ribbon = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
        ribbon.set_name("popup_separator")
        content.pack_start(ribbon, False, False, 14)

        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        buttons.set_halign(Gtk.Align.CENTER)
        content.pack_end(buttons, False, False, 0)
        buttons.pack_start(make_button("Close", "button-secondary", lambda _button: window.destroy()), False, False, 0)
        buttons.pack_start(make_button("Lovely!", "button-primary", lambda _button: None), False, False, 0)

    return window


def place_window(window: Gtk.Window, position: str) -> None:
    """Place a realized window in the requested screen corner, respecting its size."""
    screen = window.get_screen()
    monitor = screen.get_primary_monitor()
    geometry = screen.get_monitor_workarea(monitor)
    width, height = window.get_size()
    inset = 20
    x = geometry.x + inset if position.endswith("left") else geometry.x + geometry.width - width - inset
    y = geometry.y + inset if position.startswith("top") else geometry.y + geometry.height - height - inset
    window.move(x, y)


def main() -> None:
    args = parse_arguments()
    try:
        popup = build_popup(args.width, args.height, args.position, args.src, args.theme)
    except RuntimeError as error:
        print(f"index.py: {error}", file=sys.stderr)
        raise SystemExit(1) from error
    popup.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
