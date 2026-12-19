"""Shared dark-mode Windows glassmorphic `.exe` SVG theme and chrome helpers.

Every SVG produced with this module is GitHub-safe:
- Pure vector primitives, inline gradients/styles, safe <defs> bounds
- System font stacks (no external web-font fetches, no <script>, no <foreignObject>)
- Subtle SMIL/CSS motion guarded by prefers-reduced-motion
"""

from html import escape as _html_escape

# ---------------------------------------------------------------------------
# Color Palette (GitHub dark canvas + obsidian acrylic glass + cyan/emerald)
# ---------------------------------------------------------------------------
CANVAS_BG = "#0d1117"
PANEL_TOP = "#0F172A"
PANEL_BOTTOM = "#070B14"
TITLEBAR_BG = "#111827"
INNER_CARD_BG = "#0b111a"
INNER_CARD_ALT = "#0d1521"
PILL_BG = "#131c2b"
PILL_BORDER = "#2a394f"

BORDER_OUTER = "#263549"
BORDER_BEVEL = "#3b506b"
DIVIDER = "rgba(148,163,184,0.16)"

TEXT_PRIMARY = "#F1F5F9"
TEXT_SECONDARY = "#94A3B8"
TEXT_MUTED = "#64748B"
TEXT_DIM = "#475569"

CYAN = "#22D3EE"
CYAN_DARK = "#0891B2"
EMERALD = "#34D399"
EMERALD_DARK = "#10B981"
BLUE = "#3B82F6"
BLUE_DARK = "#2563EB"
VIOLET = "#A78BFA"
AMBER = "#F59E0B"
GOLD = "#FACC15"
SILVER = "#CBD5E1"

FONT_SANS = "'Segoe UI',system-ui,-apple-system,BlinkMacSystemFont,Roboto,Helvetica,Arial,sans-serif"
FONT_MONO = "ui-monospace,'Cascadia Mono','Cascadia Code',SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"


def esc(value) -> str:
    """Safely escape text for XML/SVG attributes and element bodies."""
    if value is None:
        return ""
    return _html_escape(str(value), quote=True)


def shared_defs(uid: str, width: int, height: int, rx: int = 16) -> str:
    """Return shared gradients, subtle glow filters, and clip paths."""
    return f"""  <defs>
    <linearGradient id="{uid}-panel" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{PANEL_TOP}" />
      <stop offset="100%" stop-color="{PANEL_BOTTOM}" />
    </linearGradient>
    <linearGradient id="{uid}-titlebar" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#131c2b" />
      <stop offset="100%" stop-color="#0f1726" />
    </linearGradient>
    <linearGradient id="{uid}-accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#3B82F6">
        <animate attributeName="stop-color" values="#3B82F6;#06B6D4;#10B981;#3B82F6" dur="10s" repeatCount="indefinite" />
      </stop>
      <stop offset="0.5" stop-color="#06B6D4">
        <animate attributeName="stop-color" values="#06B6D4;#10B981;#3B82F6;#06B6D4" dur="10s" repeatCount="indefinite" />
      </stop>
      <stop offset="1" stop-color="#10B981">
        <animate attributeName="stop-color" values="#10B981;#3B82F6;#06B6D4;#10B981" dur="10s" repeatCount="indefinite" />
      </stop>
    </linearGradient>
    <linearGradient id="{uid}-border" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{CYAN}" stop-opacity="0.48" />
      <stop offset="35%" stop-color="{BORDER_BEVEL}" stop-opacity="0.55" />
      <stop offset="70%" stop-color="{EMERALD}" stop-opacity="0.32" />
      <stop offset="100%" stop-color="{BORDER_OUTER}" stop-opacity="0.75" />
    </linearGradient>
    <radialGradient id="{uid}-glow-tl" cx="0%" cy="0%" r="55%">
      <stop offset="0%" stop-color="{CYAN}" stop-opacity="0.12" />
      <stop offset="100%" stop-color="{CYAN}" stop-opacity="0" />
    </radialGradient>
    <radialGradient id="{uid}-glow-br" cx="100%" cy="100%" r="50%">
      <stop offset="0%" stop-color="{EMERALD}" stop-opacity="0.09" />
      <stop offset="100%" stop-color="{EMERALD}" stop-opacity="0" />
    </radialGradient>
    <filter id="{uid}-softglow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="3.5" result="blur" />
      <feMerge>
        <feMergeNode in="blur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
    <filter id="{uid}-glow8" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="8" />
    </filter>
    <clipPath id="{uid}-clip">
      <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="{rx}" />
    </clipPath>
  </defs>"""


def shared_styles() -> str:
    """Base CSS styles including reduced-motion support."""
    return f"""  <style>
    .sans {{ font-family: {FONT_SANS}; }}
    .mono {{ font-family: {FONT_MONO}; }}
    .win-title {{ font-family: {FONT_MONO}; font-size: 12px; font-weight: 500; fill: {SILVER}; }}
    .sec-title {{ font-family: {FONT_MONO}; font-size: 11px; font-weight: 700; letter-spacing: 1.6px; fill: {TEXT_PRIMARY}; }}
    .sec-sub {{ font-family: {FONT_MONO}; font-size: 11px; fill: {TEXT_MUTED}; }}
    .label {{ font-family: {FONT_MONO}; font-size: 11.5px; fill: {TEXT_SECONDARY}; }}
    .val {{ font-family: {FONT_MONO}; font-size: 12px; font-weight: 700; fill: {TEXT_PRIMARY}; }}
    .muted {{ font-family: {FONT_MONO}; font-size: 10.5px; fill: {TEXT_MUTED}; }}
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.35; }}
    }}
    .live-dot {{ animation: pulseDot 2.2s ease-in-out infinite; }}
    @media (prefers-reduced-motion: reduce) {{
      .live-dot {{ animation: none !important; opacity: 1 !important; }}
    }}
  </style>"""


def win_controls(width: int, bar_h: int = 34, y_offset: float = 1.0) -> str:
    """Minimalist crisp Windows title-bar controls (_, square, x) on top right."""
    cy = y_offset + bar_h / 2.0
    xx = width - 22
    mx = width - 52
    nx = width - 82
    return f"""    <g stroke="{TEXT_SECONDARY}" stroke-width="1.2" fill="none" stroke-linecap="round" opacity="0.88">
      <line x1="{nx - 4.5}" y1="{cy + 0.5}" x2="{nx + 4.5}" y2="{cy + 0.5}" />
      <rect x="{mx - 4}" y="{cy - 4}" width="8" height="8" rx="0.8" />
      <line x1="{xx - 4}" y1="{cy - 4}" x2="{xx + 4}" y2="{cy + 4}" />
      <line x1="{xx + 4}" y1="{cy - 4}" x2="{xx - 4}" y2="{cy + 4}" />
    </g>"""


def window_icon(x: float, y: float) -> str:
    """Crisp miniature monochrome app window glyph for the top-left of title bars."""
    return f"""    <g transform="translate({x:.1f}, {y:.1f})">
      <rect x="0" y="0" width="13" height="11" rx="2" fill="none" stroke="{SILVER}" stroke-width="1.2" opacity="0.9" />
      <line x1="0" y1="3.6" x2="13" y2="3.6" stroke="{SILVER}" stroke-width="1.1" opacity="0.9" />
      <line x1="2.8" y1="6.8" x2="7.5" y2="6.8" stroke="{CYAN}" stroke-width="1.2" stroke-linecap="round" />
    </g>"""


def status_pill(label: str, color: str = EMERALD, dot_animated: bool = True) -> str:
    """Inline SVG tspan badge for • LIVE / • ACTIVE / • SYNCED."""
    cls = ' class="live-dot"' if dot_animated else ""
    return (
        f'<tspan fill="{esc(color)}"{cls}>&#x2022;</tspan>'
        f'<tspan fill="{esc(color)}" font-weight="700"> {esc(label)}</tspan>'
    )


def window_frame(uid: str, width: int, height: int, title: str, content: str,
                 bar_h: int = 34, rx: int = 12, aria_label: str = "",
                 animated_border: bool = True) -> str:
    """Wrap arbitrary SVG content in a dark glassmorphic Windows `.exe` frame."""
    aria = esc(aria_label or title)
    outer_y = 2
    border_svg = ""
    if animated_border:
        border_svg = (
            f'  <rect x="3" y="3" width="{width - 6}" height="{height - 6}" rx="{rx - 1}" '
            f'fill="none" stroke="url(#{uid}-accent)" stroke-width="2.4" opacity="0.35" filter="url(#{uid}-glow8)" />\n'
            f'  <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="{rx}" '
            f'fill="none" stroke="url(#{uid}-accent)" stroke-width="1.2" />'
        )
    else:
        border_svg = (
            f'  <rect x="1.5" y="1.5" width="{width - 3}" height="{height - 3}" rx="{rx}" '
            f'fill="none" stroke="url(#{uid}-border)" stroke-width="1.2" />'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="{FONT_MONO}" role="img" aria-label="{aria}">
{shared_defs(uid, width, height, rx=rx)}
{shared_styles()}
  <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="{rx}" fill="{PANEL_BOTTOM}" />
  <g clip-path="url(#{uid}-clip)">
    <rect x="2" y="2" width="{width - 4}" height="{height - 4}" fill="url(#{uid}-panel)" />
    <rect x="2" y="2" width="{width - 4}" height="{height - 4}" fill="url(#{uid}-glow-tl)" />
    <rect x="2" y="2" width="{width - 4}" height="{height - 4}" fill="url(#{uid}-glow-br)" />
    <rect x="2" y="2" width="{width - 4}" height="{bar_h}" fill="url(#{uid}-titlebar)" />
    <line x1="2" y1="{outer_y + bar_h}" x2="{width - 2}" y2="{outer_y + bar_h}" stroke="{DIVIDER}" stroke-width="1" />
{window_icon(18, outer_y + bar_h / 2.0 - 5.5)}
    <text x="38" y="{outer_y + bar_h / 2.0 + 4:.1f}" class="win-title">{esc(title)}</text>
{win_controls(width, bar_h, y_offset=outer_y)}
{content}
  </g>
  <!-- Faint 1px inner bevel -->
  <rect x="3" y="3" width="{width - 6}" height="{height - 6}" rx="{rx - 0.5}" fill="none" stroke="rgba(255,255,255,0.06)" stroke-width="1" />
{border_svg}
</svg>
"""


def section_header(x: int, y: int, title: str, right_x: int = 0,
                   status_label: str = "", status_color: str = EMERALD,
                   sub_text: str = "") -> str:
    """Consistent uppercase monospace section header with optional • STATUS."""
    if status_label:
        return (
            f'    <text x="{x}" y="{y}" class="sec-title">{esc(title)}  '
            f'{status_pill(status_label, status_color)}</text>'
        )
    if sub_text:
        return (
            f'    <text x="{x}" y="{y}" class="sec-title">{esc(title)}'
            f'  <tspan class="sec-sub">// {esc(sub_text)}</tspan></text>'
        )
    return f'    <text x="{x}" y="{y}" class="sec-title">{esc(title)}</text>'
