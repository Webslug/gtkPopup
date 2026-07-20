<p align="center">
  <img src="images/main.jpg" alt="GTK3 popup using the Aero theme" width="600">
</p>

# GTK3 Popup Sandbox

A work-in-progress GTK3 popup framework for experimenting with polished, borderless desktop forms. GTK owns the window, positioning, shape-clipped transparent corners, lifecycle, and drag behaviour; a local WebKit HTML view provides the rich inner layout, browser CSS, and carefully limited local JavaScript events.

The project is designed as a visual sandbox for dialogs, warnings, transcripts, and other reusable popup surfaces.

## Highlights

- Borderless, draggable GTK3 popup with rounded, transparent-looking corners that work on LXQt/X11 even without a compositor.
- Cairo-drawn panel bevels and native shape masks to avoid black alpha corners.
- Local HTML content with a restricted HTML-to-GTK event bridge; the example Close button closes the GTK form.
- Optional refresh of the source HTML file every 30 seconds when it changes.
- Configurable dimensions and screen positions.
- Optional always-on-top and lifecycle-controlled popup modes.
- Four selectable theme packs, each styling both the GTK parent and the inner HTML:
  - `template` — neutral grey/white (default)
  - `pink` — nursery pink
  - `aero` — cool blue, Windows Aero-inspired
  - `terminal` — green-on-black terminal

## Quick start

The project targets Ubuntu/Lubuntu with GTK3 and WebKit2 installed. See [requirements.txt](requirements.txt) for the Python packages and the required system bindings.

```bash
python3 index.py src=example.html
python3 index.py src=example.html theme=aero
python3 index.py --width 520 --height 360 --position top-right --theme terminal
```

Supported positions: `center`, `top-left`, `top-right`, `bottom-left`, and `bottom-right`.

## Themes

Theme packs live under `css/<theme-name>/` and contain two stylesheets:

```text
css/aero/index.css  # GTK parent form
css/aero/html.css   # inner HTML document
```

`index.py` validates the chosen theme and applies it to both layers. Set `ENABLE_RUNTIME_THEME_SWITCHING = True` to activate the theme-preview buttons in `html/example.html` and switch packs while the popup is open.

## Popup controls

The main behavioural constants are near the top of [index.py](index.py):

```python
ON_TOP = False                       # Keep the popup above other windows.
ENABLE_WINDOW_DRAG = True            # Drag from the outer edge of the form.
WINDOW_DRAG_EDGE_RATIO = 0.05        # Draggable perimeter as a percentage.
NO_CLOSE = False                     # Block user/window-manager close requests.
AUTO_CLOSE_AFTER_SECONDS = None      # Or set a positive timeout in seconds.
```

When `NO_CLOSE` is enabled, the popup also requests that LXQt omit it from the taskbar. Application code can still close it through the approved `close_popup(window)` function or an expiry timeout.

## Project layout

```text
index.py             GTK3 window, HTML bridge, themes, geometry, and lifecycle
html/example.html     Structural local HTML popup example
js/popup-events.js    Trusted local HTML-to-GTK event bridge
css/                  Theme packs for GTK and browser CSS
influences/           Original visual references
images/main.jpg       README screenshot
```

## Status

This is an active UI experiment, not a finished application framework. The visual baseline, theme selection, local HTML rendering, edge dragging, and popup controls are working; theme refinement and new popup templates are ongoing.
