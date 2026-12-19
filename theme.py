"""Shared dark/light Windows glassmorphic `.exe` SVG theme and chrome helpers.

Every SVG produced with this module is GitHub-safe:
- Pure vector primitives, inline gradients/styles, safe <defs> bounds
- System font stacks (no external web-font fetches, no <script>, no <foreignObject>)
- Subtle SMIL/CSS motion guarded by prefers-reduced-motion
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape as _html_escape


@dataclass(frozen=True)
class Theme:
    mode: str
    canvas_bg: str
    panel_top: str
    panel_bottom: str
    titlebar_top: str
    titlebar_bottom: str
    inner_card_bg: str
    inner_card_alt: str
    pill_bg: str
    pill_border: str
    border_outer: str
    border_bevel: str
    inner_bevel: str
    divider: str
    leader_dot: str
    text_primary: str
    text_secondary: str
    text_muted: str
    text_dim: str
    title_text: str
    cyan: str
    cyan_dark: str
    emerald: str
    emerald_dark: str
    blue: str
    blue_dark: str
    violet: str
    amber: str
    gold: str
    silver: str
    accent_start: str
    accent_mid: str
    accent_end: str
    glow_tl_opacity: str
    glow_br_opacity: str
    border_glow_opacity: str
    grid_line: str
    tile_bg: str


DARK_THEME = Theme(
    mode="dark",
    canvas_bg="#0d1117",
    panel_top="#0F172A",
    panel_bottom="#070B14",
    titlebar_top="#131c2b",
    titlebar_bottom="#0f1726",
    inner_card_bg="#0b111a",
    inner_card_alt="#0d1521",
    pill_bg="#131c2b",
    pill_border="#2a394f",
    border_outer="#263549",
    border_bevel="#3b506b",
    inner_bevel="rgba(255,255,255,0.06)",
    divider="rgba(148,163,184,0.16)",
    leader_dot="rgba(148,163,184,0.32)",
    text_primary="#F1F5F9",
    text_secondary="#94A3B8",
    text_muted="#64748B",
    text_dim="#475569",
    title_text="#CBD5E1",
    cyan="#22D3EE",
    cyan_dark="#0891B2",
    emerald="#34D399",
    emerald_dark="#10B981",
    blue="#3B82F6",
    blue_dark="#2563EB",
    violet="#A78BFA",
    amber="#F59E0B",
    gold="#FACC15",
    silver="#CBD5E1",
    accent_start="#3B82F6",
    accent_mid="#06B6D4",
    accent_end="#10B981",
    glow_tl_opacity="0.12",
    glow_br_opacity="0.09",
    border_glow_opacity="0.35",
    grid_line="rgba(34,211,238,0.08)",
    tile_bg="#04070F",
)

LIGHT_THEME = Theme(
    mode="light",
    canvas_bg="#ffffff",
    panel_top="#FFFFFF",
    panel_bottom="#F1F5F9",
    titlebar_top="#E8EEF5",
    titlebar_bottom="#F1F5F9",
    inner_card_bg="#FFFFFF",
    inner_card_alt="#F8FAFC",
    pill_bg="#E2E8F0",
    pill_border="#CBD5E1",
    border_outer="#CBD5E1",
    border_bevel="#94A3B8",
    inner_bevel="rgba(255,255,255,0.82)",
    divider="rgba(15,23,42,0.12)",
    leader_dot="rgba(51,65,85,0.30)",
    text_primary="#0F172A",
    text_secondary="#334155",
    text_muted="#64748B",
    text_dim="#94A3B8",
    title_text="#1E293B",
    cyan="#0284C7",
    cyan_dark="#0369A1",
    emerald="#059669",
    emerald_dark="#047857",
    blue="#2563EB",
    blue_dark="#1D4ED8",
    violet="#7C3AED",
    amber="#D97706",
    gold="#CA8A04",
    silver="#475569",
    accent_start="#2563EB",
    accent_mid="#0284C7",
    accent_end="#059669",
    glow_tl_opacity="0.07",
    glow_br_opacity="0.06",
    border_glow_opacity="0.14",
    grid_line="rgba(2,132,199,0.09)",
    tile_bg="#F8FAFC",
)

THEMES = {"dark": DARK_THEME, "light": LIGHT_THEME}

# Backward-compatible dark-mode constants for existing scripts
CANVAS_BG = DARK_THEME.canvas_bg
PANEL_TOP = DARK_THEME.panel_top
PANEL_BOTTOM = DARK_THEME.panel_bottom
TITLEBAR_BG = DARK_THEME.titlebar_top
INNER_CARD_BG = DARK_THEME.inner_card_bg
INNER_CARD_ALT = DARK_THEME.inner_card_alt
PILL_BG = DARK_THEME.pill_bg
PILL_BORDER = DARK_THEME.pill_border
BORDER_OUTER = DARK_THEME.border_outer
BORDER_BEVEL = DARK_THEME.border_bevel
DIVIDER = DARK_THEME.divider
TEXT_PRIMARY = DARK_THEME.text_primary
TEXT_SECONDARY = DARK_THEME.text_secondary
TEXT_MUTED = DARK_THEME.text_muted
TEXT_DIM = DARK_THEME.text_dim
CYAN = DARK_THEME.cyan
CYAN_DARK = DARK_THEME.cyan_dark
EMERALD = DARK_THEME.emerald
EMERALD_DARK = DARK_THEME.emerald_dark
BLUE = DARK_THEME.blue
BLUE_DARK = DARK_THEME.blue_dark
VIOLET = DARK_THEME.violet
AMBER = DARK_THEME.amber
GOLD = DARK_THEME.gold
SILVER = DARK_THEME.silver

FONT_SANS = "'Segoe UI',system-ui,-apple-system,BlinkMacSystemFont,Roboto,Helvetica,Arial,sans-serif"
FONT_MONO = "ui-monospace,'Cascadia Mono','Cascadia Code',SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"


def get_theme(mode: str = "dark") -> Theme:
    key = mode.lower().strip()
    if key not in THEMES:
        raise ValueError(f"Unsupported theme mode '{mode}'. Use 'dark' or 'light'.")
    return THEMES[key]


def _resolve_uid(uid: str, t: Theme) -> str:
    suffix = f"-{t.mode}"
    return uid if uid.endswith(suffix) else f"{uid}{suffix}"


def esc(value) -> str:
    """Safely escape text for XML/SVG attributes and element bodies."""
    if value is None:
        return ""
    return _html_escape(str(value), quote=True)


def shared_defs(uid: str, width: int, height: int, rx: int = 12, mode: str = "dark") -> str:
    """Return shared gradients, subtle glow filters, and clip paths."""
    t = get_theme(mode)
    u = _resolve_uid(uid, t)
    return f"""  <defs>
    <linearGradient id="{u}-panel" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t.panel_top}" />
      <stop offset="100%" stop-color="{t.panel_bottom}" />
    </linearGradient>
    <linearGradient id="{u}-titlebar" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t.titlebar_top}" />
      <stop offset="100%" stop-color="{t.titlebar_bottom}" />
    </linearGradient>
    <linearGradient id="{u}-accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{t.accent_start}">
        <animate attributeName="stop-color" values="{t.accent_start};{t.accent_mid};{t.accent_end};{t.accent_start}" dur="10s" repeatCount="indefinite" />
      </stop>
      <stop offset="0.5" stop-color="{t.accent_mid}">
        <animate attributeName="stop-color" values="{t.accent_mid};{t.accent_end};{t.accent_start};{t.accent_mid}" dur="10s" repeatCount="indefinite" />
      </stop>
      <stop offset="1" stop-color="{t.accent_end}">
        <animate attributeName="stop-color" values="{t.accent_end};{t.accent_start};{t.accent_mid};{t.accent_end}" dur="10s" repeatCount="indefinite" />
      </stop>
    </linearGradient>
    <linearGradient id="{u}-border" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t.cyan}" stop-opacity="0.48" />
      <stop offset="35%" stop-color="{t.border_bevel}" stop-opacity="0.55" />
      <stop offset="70%" stop-color="{t.emerald}" stop-opacity="0.34" />
      <stop offset="100%" stop-color="{t.border_outer}" stop-opacity="0.80" />
    </linearGradient>
    <radialGradient id="{u}-glow-tl" cx="0%" cy="0%" r="55%">
      <stop offset="0%" stop-color="{t.cyan}" stop-opacity="{t.glow_tl_opacity}" />
      <stop offset="100%" stop-color="{t.cyan}" stop-opacity="0" />
    </radialGradient>
    <radialGradient id="{u}-glow-br" cx="100%" cy="100%" r="50%">
      <stop offset="0%" stop-color="{t.emerald}" stop-opacity="{t.glow_br_opacity}" />
      <stop offset="100%" stop-color="{t.emerald}" stop-opacity="0" />
    </radialGradient>
    <filter id="{u}-softglow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="3.2" result="blur" />
      <feMerge>
        <feMergeNode in="blur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
    <filter id="{u}-glow8" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="8" />
    </filter>
    <clipPath id="{u}-clip">
      <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="{rx}" />
    </clipPath>
  </defs>"""


def shared_styles(mode: str = "dark") -> str:
    """Base CSS styles including reduced-motion support."""
    t = get_theme(mode)
    return f"""  <style>
    .sans {{ font-family: {FONT_SANS}; }}
    .mono {{ font-family: {FONT_MONO}; }}
    .win-title {{ font-family: {FONT_MONO}; font-size: 12px; font-weight: 500; fill: {t.title_text}; }}
    .sec-title {{ font-family: {FONT_MONO}; font-size: 11px; font-weight: 700; letter-spacing: 1.6px; fill: {t.text_primary}; }}
    .sec-sub {{ font-family: {FONT_MONO}; font-size: 11px; fill: {t.text_muted}; }}
    .label {{ font-family: {FONT_MONO}; font-size: 11.5px; fill: {t.text_secondary}; }}
    .val {{ font-family: {FONT_MONO}; font-size: 12px; font-weight: 700; fill: {t.text_primary}; }}
    .muted {{ font-family: {FONT_MONO}; font-size: 10.5px; fill: {t.text_muted}; }}
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.35; }}
    }}
    .live-dot {{ animation: pulseDot 2.2s ease-in-out infinite; }}
    @media (prefers-reduced-motion: reduce) {{
      .live-dot {{ animation: none !important; opacity: 1 !important; }}
    }}
  </style>"""


def win_controls(width: int, bar_h: int = 34, y_offset: float = 2.0, mode: str = "dark") -> str:
    """Minimalist crisp Windows title-bar controls (_, square, x) on top right."""
    t = get_theme(mode)
    cy = y_offset + bar_h / 2.0
    xx = width - 22
    mx = width - 52
    nx = width - 82
    return f"""    <g stroke="{t.text_secondary}" stroke-width="1.2" fill="none" stroke-linecap="round" opacity="0.88">
      <line x1="{nx - 4.5}" y1="{cy + 0.5}" x2="{nx + 4.5}" y2="{cy + 0.5}" />
      <rect x="{mx - 4}" y="{cy - 4}" width="8" height="8" rx="0.8" />
      <line x1="{xx - 4}" y1="{cy - 4}" x2="{xx + 4}" y2="{cy + 4}" />
      <line x1="{xx + 4}" y1="{cy - 4}" x2="{xx - 4}" y2="{cy + 4}" />
    </g>"""


def window_icon(x: float, y: float, mode: str = "dark") -> str:
    """Crisp miniature monochrome app window glyph for the top-left of title bars."""
    t = get_theme(mode)
    return f"""    <g transform="translate({x:.1f}, {y:.1f})">
      <rect x="0" y="0" width="13" height="11" rx="2" fill="none" stroke="{t.silver}" stroke-width="1.2" opacity="0.9" />
      <line x1="0" y1="3.6" x2="13" y2="3.6" stroke="{t.silver}" stroke-width="1.1" opacity="0.9" />
      <line x1="2.8" y1="6.8" x2="7.5" y2="6.8" stroke="{t.cyan}" stroke-width="1.2" stroke-linecap="round" />
    </g>"""


def status_pill(label: str, color: str | None = None, dot_animated: bool = True, mode: str = "dark") -> str:
    """Inline SVG tspan badge for • LIVE / • ACTIVE / • SYNCED."""
    t = get_theme(mode)
    c = color or t.emerald
    cls = ' class="live-dot"' if dot_animated else ""
    return (
        f'<tspan fill="{esc(c)}"{cls}>&#x2022;</tspan>'
        f'<tspan fill="{esc(c)}" font-weight="700"> {esc(label)}</tspan>'
    )


def window_frame(uid: str, width: int, height: int, title: str, content: str,
                 bar_h: int = 34, rx: int = 12, aria_label: str = "",
                 animated_border: bool = True, mode: str = "dark") -> str:
    """Wrap arbitrary SVG content in a dark or light glassmorphic Windows `.exe` frame."""
    t = get_theme(mode)
    u = _resolve_uid(uid, t)
    aria = esc(aria_label or title)
    outer_y = 2
    if animated_border:
        border_svg = (
            f'  <rect x="3" y="3" width="{width - 6}" height="{height - 6}" rx="{rx - 1}" '
            f'fill="none" stroke="url(#{u}-accent)" stroke-width="2.4" '
            f'opacity="{t.border_glow_opacity}" filter="url(#{u}-glow8)" />\n'
            f'  <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="{rx}" '
            f'fill="none" stroke="url(#{u}-accent)" stroke-width="1.25" />'
        )
    else:
        border_svg = (
            f'  <rect x="1.5" y="1.5" width="{width - 3}" height="{height - 3}" rx="{rx}" '
            f'fill="none" stroke="url(#{u}-border)" stroke-width="1.2" />'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="{FONT_MONO}" role="img" aria-label="{aria}">
{shared_defs(u, width, height, rx=rx, mode=t.mode)}
{shared_styles(mode=t.mode)}
  <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="{rx}" fill="{t.panel_bottom}" />
  <g clip-path="url(#{u}-clip)">
    <rect x="2" y="2" width="{width - 4}" height="{height - 4}" fill="url(#{u}-panel)" />
    <rect x="2" y="2" width="{width - 4}" height="{height - 4}" fill="url(#{u}-glow-tl)" />
    <rect x="2" y="2" width="{width - 4}" height="{height - 4}" fill="url(#{u}-glow-br)" />
    <rect x="2" y="2" width="{width - 4}" height="{bar_h}" fill="url(#{u}-titlebar)" />
    <line x1="2" y1="{outer_y + bar_h}" x2="{width - 2}" y2="{outer_y + bar_h}" stroke="{t.divider}" stroke-width="1" />
{window_icon(18, outer_y + bar_h / 2.0 - 5.5, mode=t.mode)}
    <text x="38" y="{outer_y + bar_h / 2.0 + 4:.1f}" class="win-title">{esc(title)}</text>
{win_controls(width, bar_h, y_offset=outer_y, mode=t.mode)}
{content}
  </g>
  <rect x="3" y="3" width="{width - 6}" height="{height - 6}" rx="{rx - 0.5}" fill="none" stroke="{t.inner_bevel}" stroke-width="1" />
{border_svg}
</svg>
"""


def section_header(x: int, y: int, title: str, right_x: int = 0,
                   status_label: str = "", status_color: str | None = None,
                   sub_text: str = "", mode: str = "dark") -> str:
    """Consistent uppercase monospace section header with optional • STATUS."""
    t = get_theme(mode)
    if status_label:
        pill = status_pill(status_label, status_color or t.emerald, mode=t.mode)
        if right_x:
            return (
                f'    <text x="{x}" y="{y}" class="sec-title">{esc(title)}</text>\n'
                f'    <text x="{right_x}" y="{y}" text-anchor="end" font-family="{FONT_MONO}" font-size="11">{pill}</text>'
            )
        return f'    <text x="{x}" y="{y}" class="sec-title">{esc(title)}  {pill}</text>'
    if sub_text:
        return (
            f'    <text x="{x}" y="{y}" class="sec-title">{esc(title)}'
            f'  <tspan class="sec-sub">// {esc(sub_text)}</tspan></text>'
        )
    return f'    <text x="{x}" y="{y}" class="sec-title">{esc(title)}</text>'


def dotted_leader_row(x_left: int, x_right: int, y: int, key: str, value: str,
                      font_size: float = 13.5, mode: str = "dark",
                      href: str | None = None, key_color: str | None = None) -> str:
    """Render a key ..... value row using vector dotted leaders (no drifting ASCII dots)."""
    t = get_theme(mode)
    char_w = font_size * 0.605
    k_color = key_color or t.cyan
    key_end = x_left + (len(key) * char_w if key else -10.0)
    val_start = x_right - (len(value) * char_w)
    leader_x1 = key_end + 10.0
    leader_x2 = val_start - 10.0
    parts = []
    if key:
        parts.append(
            f'<text x="{x_left}" y="{y}" font-family="{FONT_MONO}" font-size="{font_size}" '
            f'fill="{k_color}">{esc(key)}</text>'
        )
    if leader_x2 > leader_x1 + 8:
        parts.append(
            f'<line x1="{leader_x1:.1f}" y1="{y - 4:.1f}" x2="{leader_x2:.1f}" y2="{y - 4:.1f}" '
            f'stroke="{t.leader_dot}" stroke-width="1" stroke-dasharray="1 6" stroke-linecap="round" />'
        )
    parts.append(
        f'<text x="{x_right}" y="{y}" text-anchor="end" font-family="{FONT_MONO}" '
        f'font-size="{font_size}" font-weight="600" fill="{t.text_primary}">{esc(value)}</text>'
    )
    inner = " ".join(parts)
    if href:
        return f'    <a href="{esc(href)}" target="_blank">{inner}</a>'
    return f"    {inner}"
