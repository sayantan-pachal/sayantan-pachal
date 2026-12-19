"""Generate assets/profile.svg (profile.exe), tech-stack.svg, and taskbar buttons.

Exact visual fidelity & coordinates:
- Canvas: 1180 x 630 (outer rect x=2 y=2 w=1176 h=626 rx=16)
- Windows glassmorphic `.exe` title bar (height 46px, y=2..48) with icon, `profile.exe`, _, square, x
- Left VISUAL.MAP (x=36 y=84 w=400 h=512 rx=10):
  14s cross-fade (begin=2.0s) + 6 tvlight particles between:
  1. Real base64-encoded homeIntroPicture.jpg (data:image/jpeg;base64,...)
  2. Exact verbatim Sp orbital logo SVG with ORION // CORE.IDENTITY beneath at y=572
- Right SYSTEM.INFO:
  Vector dotted leaders, exact y baselines 162..570, clickable <a href> links, footer prompt at y=598.
"""

import base64
import os
from typing import List, Optional, Tuple

import theme

PORTRAIT_PATH = "homeIntroPicture.jpg"

# Exact row data & y baselines matching the spec (no overlap, no clipping)
SPEC_ROWS: List[Tuple[int, str, str, Optional[str]]] = [
    (162, "Subject", "Sayantan Pachal", None),
    (183, "Role", "CSE Student | Full-Stack Developer | AI Enthusiast", None),
    (204, "Origin", "Howrah, West Bengal, India", None),
    (225, "Education", "B.Tech CSE, B. P. Poddar Institute (BPPIMT), Kolkata", None),
    (246, "Status", "Building Full-Stack + AI Systems | Scaling ORION", None),
    (267, "", "Open to Internship Opportunities", None),
    (288, "Organization", "Founder + Core Architect, ORION", None),
    (312, "ToolChain", "React, Node.js, Express, Three.js, Tailwind, Git", None),
    (333, "", "VS Code, Vercel, Render, Firebase, MongoDB, FastAPI", None),
    (354, "Core.Lang", "Java, C++, Python, JavaScript, TypeScript, C", None),
    (375, "Core.Frontend", "React.js, Three.js, R3F, Tailwind CSS, HTML5", None),
    (396, "Core.Backend", "Node.js, Express.js, FastAPI, Flask, Apps Script", None),
    (417, "Core.Database", "MongoDB Atlas, Firebase Firestore, Google Sheets", None),
    (438, "Core.Infra", "Git, GitHub, Vercel, Render, Cloudinary", None),
]

CONTACT_ROWS: List[Tuple[int, str, str, str]] = [
    (486, "Grid.Mail", "mailto:pachalsayantan@gmail.com", "mailto:pachalsayantan@gmail.com"),
    (507, "Grid.Portfolio", "https://www.sayantanpachal.me", "https://www.sayantanpachal.me"),
    (528, "Grid.LinkedIn", "https://www.linkedin.com/in/sayantan-pachal/", "https://www.linkedin.com/in/sayantan-pachal/"),
    (549, "Grid.GitHub", "https://github.com/sayantan-pachal", "https://github.com/sayantan-pachal"),
    (570, "Grid.Instagram", "https://www.instagram.com/sayantan_pachal/", "https://www.instagram.com/sayantan_pachal/"),
]

# Monospace font estimate at font-size="13.5"
KEY_X = 470.0
VAL_END_X = 1125.0
CHAR_W = 8.15


def encode_portrait_jpeg_data_uri(path: str = PORTRAIT_PATH) -> str:
    """Read homeIntroPicture.jpg from repo root and return a data:image/jpeg;base64,... URI."""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Required portrait file not found: {path}")
    with open(path, "rb") as f:
        raw = f.read()
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def _leader_line(y: int, key: str, value: str) -> str:
    """Render a crisp vector dotted leader line between key and right-aligned value."""
    key_end = KEY_X + (len(key) * CHAR_W) if key else KEY_X - 10.0
    val_start = VAL_END_X - (len(value) * CHAR_W)
    x1 = key_end + 10.0
    x2 = val_start - 10.0
    if x2 <= x1:
        return ""
    return (
        f'<line x1="{x1:.1f}" y1="{y - 4}" x2="{x2:.1f}" y2="{y - 4}" '
        f'stroke="rgba(148,163,184,0.32)" stroke-width="1" '
        f'stroke-dasharray="1 6" stroke-linecap="round" />'
    )


def _render_row(y: int, key: str, value: str, href: Optional[str] = None) -> str:
    key_el = (
        f'<text x="{KEY_X:.0f}" y="{y}" font-size="13.5" fill="#22D3EE">{theme.esc(key)}</text>'
        if key
        else ""
    )
    leader_el = _leader_line(y, key, value)
    val_el = (
        f'<text x="{VAL_END_X:.0f}" y="{y}" text-anchor="end" font-size="13.5" '
        f'font-weight="600" fill="#F1F5F9">{theme.esc(value)}</text>'
    )
    inner = f"{key_el}{leader_el}{val_el}"
    if href:
        return f'    <a href="{theme.esc(href)}" target="_blank" rel="noopener noreferrer">{inner}</a>'
    return f"    <g>{inner}</g>"


def build_profile_svg(output_path: str = os.path.join("assets", "profile.svg")) -> None:
    width, height = 1180, 630
    portrait_uri = encode_portrait_jpeg_data_uri(PORTRAIT_PATH)

    spec_lines = [_render_row(y, k, v, href) for y, k, v, href in SPEC_ROWS]
    contact_lines = [_render_row(y, k, v, href) for y, k, v, href in CONTACT_ROWS]

    # Exact verbatim Sp orbital logo defs & primitives
    extra_defs = f"""  <defs>
    <!-- Scanline Gradient -->
    <linearGradient id="scanGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#22D3EE" stop-opacity="0" />
      <stop offset="50%" stop-color="#22D3EE" stop-opacity="0.25" />
      <stop offset="100%" stop-color="#34D399" stop-opacity="0" />
    </linearGradient>

    <!-- Exact Sp Logo Gradients -->
    <linearGradient id="blueShade" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0284c7" />
      <stop offset="100%" stop-color="#06b6d4" />
    </linearGradient>
    <linearGradient id="blueToGreen" x1="0%" y1="20%" x2="100%" y2="80%">
      <stop offset="0%" stop-color="#06b6d4" />
      <stop offset="55%" stop-color="#10b981" />
      <stop offset="100%" stop-color="#34d399" />
    </linearGradient>
    <linearGradient id="orangeToYellow" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#f97316" />
      <stop offset="50%" stop-color="#f59e0b" />
      <stop offset="100%" stop-color="#facc15" />
    </linearGradient>
    <linearGradient id="orbitStroke" x1="0%" y1="100%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#06b6d4" />
      <stop offset="50%" stop-color="#10b981" />
      <stop offset="100%" stop-color="#f59e0b" />
    </linearGradient>
    <clipPath id="mainOvalClip">
      <ellipse cx="250" cy="215" rx="230" ry="152" transform="rotate(14 250 215)" />
    </clipPath>

    <!-- Viewport Glow & Clip -->
    <filter id="glow3" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="3" />
    </filter>
    <filter id="txtGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="0.9" result="b" />
      <feMerge>
        <feMergeNode in="b" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
    <clipPath id="visualClip">
      <rect x="36" y="84" width="400" height="512" rx="10" />
    </clipPath>

    <!-- Transition Particle Node -->
    <rect id="tvlight" width="3" height="3" rx="1" fill="#22D3EE" />
  </defs>"""

    content = f"""{extra_defs}
    <!-- Left Panel: VISUAL.MAP -->
    <text x="38" y="74" font-size="10" letter-spacing="3" fill="#64748B">VISUAL.MAP</text>
    <rect x="36" y="84" width="400" height="512" rx="10" fill="none" stroke="#22D3EE" stroke-width="2" opacity="0.52" filter="url(#glow3)" />
    <rect x="36" y="84" width="400" height="512" rx="10" fill="#04070F" stroke="rgba(34,211,238,0.40)" />

    <!-- Clipped Visual Viewport -->
    <g clip-path="url(#visualClip)">
      <!-- Subtle Cyan Grid Lines -->
      <g stroke="rgba(34,211,238,0.07)" stroke-width="1">
        <line x1="36" y1="169" x2="436" y2="169" />
        <line x1="36" y1="254" x2="436" y2="254" />
        <line x1="36" y1="340" x2="436" y2="340" />
        <line x1="36" y1="425" x2="436" y2="425" />
        <line x1="36" y1="510" x2="436" y2="510" />
        <line x1="116" y1="84" x2="116" y2="596" />
        <line x1="196" y1="84" x2="196" y2="596" />
        <line x1="276" y1="84" x2="276" y2="596" />
        <line x1="356" y1="84" x2="356" y2="596" />
      </g>

      <!-- VISUAL 1: Real Base64 Portrait Photo (homeIntroPicture.jpg) -->
      <g opacity="1">
        <animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0.00;0.42;0.50;0.92;1.00" dur="14s" begin="2.0s" repeatCount="indefinite" />
        <image href="{portrait_uri}" x="36" y="84" width="400" height="512" preserveAspectRatio="xMidYMid slice" />
        <rect x="36" y="84" width="400" height="512" fill="rgba(4,7,15,0.18)" />
        <rect x="48" y="556" width="186" height="24" rx="4" fill="rgba(4,7,15,0.78)" stroke="rgba(34,211,238,0.40)" stroke-width="1" />
        <text x="60" y="572" font-size="10" letter-spacing="2" fill="#22D3EE">ID // SAYANTAN.PACHAL</text>
      </g>

      <!-- VISUAL 2: Exact Verbatim "Sp" Orbital Logo -->
      <g opacity="0">
        <animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0.00;0.42;0.50;0.92;1.00" dur="14s" begin="2.0s" repeatCount="indefinite" />
        <svg x="46" y="170" width="380" height="320" viewBox="0 0 500 420">
          <g clip-path="url(#mainOvalClip)">
            <rect x="-50" y="-50" width="600" height="265" transform="rotate(-35 255 210)" fill="url(#blueShade)" />
            <rect x="-50" y="210" width="600" height="300" transform="rotate(-35 255 210)" fill="url(#orangeToYellow)" />
            <ellipse cx="255" cy="210" rx="225" ry="132" transform="rotate(-35 255 210)" fill="url(#blueToGreen)" stroke="#050b14" stroke-width="2" stroke-opacity="0.25" />
          </g>
          <ellipse cx="250" cy="215" rx="230" ry="152" transform="rotate(14 250 215)" fill="none" stroke="#ffffff" stroke-opacity="0.2" stroke-width="2" />
          <ellipse cx="255" cy="210" rx="225" ry="132" transform="rotate(-35 255 210)" fill="none" stroke="url(#orbitStroke)" stroke-width="6" />
          <path d="M 0 -38 Q 3 -7 38 0 Q 3 7 0 38 Q -3 7 -38 0 Q -3 -7 0 -38 Z" transform="translate(448, 92)" fill="url(#orangeToYellow)" stroke="#050b14" stroke-width="2.5" />
          <path d="M 0 -38 Q 3 -7 38 0 Q 3 7 0 38 Q -3 7 -38 0 Q -3 -7 0 -38 Z" transform="translate(62, 336)" fill="url(#blueToGreen)" stroke="#050b14" stroke-width="2.5" />
          <text x="252" y="262" text-anchor="middle" font-family="Georgia, 'Times New Roman', Times, serif" font-size="175" font-weight="500" fill="#050b14" letter-spacing="-2">Sp</text>
        </svg>
        <text x="236" y="572" text-anchor="middle" font-size="10" letter-spacing="2.5" fill="#34D399" opacity="0.9">ORION // CORE.IDENTITY</text>
      </g>

      <!-- 6 Transition Particles -->
      <g opacity="0">
        <animate attributeName="opacity" values="0;0.85;0;0;0.85;0" keyTimes="0.00;0.46;0.54;0.88;0.96;1.00" dur="14s" begin="2.0s" repeatCount="indefinite" />
        <use href="#tvlight" x="110" y="180" />
        <use href="#tvlight" x="340" y="210" />
        <use href="#tvlight" x="150" y="420" />
        <use href="#tvlight" x="310" y="450" />
        <use href="#tvlight" x="236" y="140" />
        <use href="#tvlight" x="236" y="510" />
      </g>

      <!-- Animated Cyber Scanline -->
      <rect x="36" y="84" width="400" height="60" fill="url(#scanGrad)">
        <animateTransform attributeName="transform" type="translate" values="0 -60; 0 512; 0 -60" dur="7s" repeatCount="indefinite" />
      </rect>
    </g>

    <!-- Corner HUD Brackets -->
    <path d="M 50 84 L 36 84 L 36 98" fill="none" stroke="#22D3EE" stroke-width="2" opacity="0.85" />
    <path d="M 422 84 L 436 84 L 436 98" fill="none" stroke="#22D3EE" stroke-width="2" opacity="0.85" />
    <path d="M 50 596 L 36 596 L 36 582" fill="none" stroke="#22D3EE" stroke-width="2" opacity="0.85" />
    <path d="M 422 596 L 436 596 L 436 582" fill="none" stroke="#22D3EE" stroke-width="2" opacity="0.85" />

    <!-- Right Panel: SYSTEM.INFO Header -->
    <text x="470" y="106" font-size="13" letter-spacing="2" fill="#22D3EE" filter="url(#txtGlow)">SYSTEM.INFO</text>
    <line x1="572" y1="102" x2="1062" y2="102" stroke="rgba(148,163,184,0.16)" />
    <text x="1125" y="106" text-anchor="end" font-size="12" fill="#34D399" font-weight="700">
      <tspan class="live-dot">&#x25CF;</tspan> LIVE
    </text>

    <!-- Email Highlight Pill -->
    <a href="mailto:pachalsayantan@gmail.com" target="_blank" rel="noopener noreferrer">
      <rect x="470" y="122" width="225" height="22" rx="4" fill="rgba(37,99,235,0.22)" stroke="rgba(96,165,250,0.35)" stroke-width="1" />
      <text x="479" y="137" font-size="13.5" font-weight="700" fill="#60A5FA">pachalsayantan@gmail.com</text>
    </a>
    <line x1="705" y1="133" x2="1125" y2="133" stroke="rgba(148,163,184,0.16)" />

    <!-- SYSTEM.INFO Rows (immediately readable opacity="1") -->
{chr(10).join(spec_lines)}

    <!-- Contact Section Divider -->
    <text x="470" y="464" font-size="13.5" fill="#94A3B8">- Contact</text>
    <line x1="554" y1="460" x2="1125" y2="460" stroke="rgba(148,163,184,0.24)" stroke-width="1" />

    <!-- Contact Grid Rows (clickable, immediately readable) -->
{chr(10).join(contact_lines)}

    <!-- Footer Prompt (28px below Grid.Instagram, 32px above bottom edge) -->
    <text x="470" y="598" font-size="13.5" fill="#94A3B8">&#x25B8; More about me and projects below in README &#x2193; <tspan fill="#22D3EE">&#x2588;<animate attributeName="fill-opacity" values="1;0;1" dur="1s" repeatCount="indefinite" /></tspan></text>"""

    svg = theme.window_frame(
        uid="prof",
        width=width,
        height=height,
        title="profile.exe",
        content=content,
        bar_h=46,
        rx=16,
        aria_label="Sayantan Pachal — profile.exe",
        animated_border=True,
    )
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)


def build_tech_stack_svg(output_path: str = os.path.join("assets", "tech-stack.svg")) -> None:
    """Single row of crisp monochrome silver/slate glass-styled tech stack chips."""
    techs = [
        ("Java", "Jv"),
        ("C", "C"),
        ("C++", "C++"),
        ("Python", "Py"),
        ("JavaScript", "JS"),
        ("TypeScript", "TS"),
        ("React", "Re"),
        ("Three.js", "3D"),
        ("Node.js", "Nd"),
        ("Express", "ex"),
        ("FastAPI", "FA"),
        ("MongoDB", "Mg"),
        ("Firebase", "Fb"),
        ("Git", "Gt"),
        ("GitHub", "GH"),
    ]
    chip_w, chip_h, gap = 42, 34, 9
    total_w = len(techs) * chip_w + (len(techs) - 1) * gap + 24
    total_h = 46

    chips = []
    for i, (label, glyph) in enumerate(techs):
        x = 12 + i * (chip_w + gap)
        y = 6
        chips.append(
            f'  <g>\n'
            f'    <title>{theme.esc(label)}</title>\n'
            f'    <rect x="{x}" y="{y}" width="{chip_w}" height="{chip_h}" rx="7" '
            f'fill="#121a26" stroke="#2c3a4f" stroke-width="1" />\n'
            f'    <rect x="{x + 1}" y="{y + 1}" width="{chip_w - 2}" height="{chip_h / 2:.1f}" rx="6" '
            f'fill="#ffffff" fill-opacity="0.03" />\n'
            f'    <text x="{x + chip_w / 2:.1f}" y="{y + 21}" text-anchor="middle" '
            f'font-family="{theme.FONT_MONO}" font-size="11.5" font-weight="700" fill="{theme.SILVER}">{theme.esc(glyph)}</text>\n'
            f'  </g>'
        )

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" '
        f'viewBox="0 0 {total_w} {total_h}" role="img" aria-label="Tech Stack">\n'
        + "\n".join(chips)
        + "\n</svg>\n"
    )
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)


def _build_pill_button(
    output_path: str,
    width: int,
    prefix: str,
    highlight: str,
    accent: str,
    bg_tint: str,
    icon_svg: str,
) -> None:
    height = 38
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{theme.esc(prefix)} {theme.esc(highlight)}">
  <rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="8"
        fill="{bg_tint}" stroke="{accent}" stroke-opacity="0.45" stroke-width="1.1" />
  <rect x="1.5" y="1.5" width="{width - 3}" height="{height - 3}" rx="7"
        fill="none" stroke="#ffffff" stroke-opacity="0.05" stroke-width="0.9" />
  {icon_svg}
  <text x="{width / 2 + 11:.1f}" y="23" text-anchor="middle" font-family="{theme.FONT_MONO}" font-size="11.5" letter-spacing="0.6">
    <tspan fill="{theme.SILVER}" font-weight="600">{theme.esc(prefix)} </tspan>
    <tspan fill="{accent}" font-weight="700">{theme.esc(highlight)}</tspan>
  </text>
</svg>
"""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)


def build_taskbar_buttons() -> None:
    _build_pill_button(
        os.path.join("assets", "btn-portfolio.svg"),
        width=286,
        prefix="PORTFOLIO:",
        highlight="SAYANTANPACHAL.ME",
        accent=theme.CYAN,
        bg_tint="#101d2b",
        icon_svg=f'<polygon points="22,12 29,25 15,25" fill="{theme.SILVER}" />',
    )
    _build_pill_button(
        os.path.join("assets", "btn-linkedin.svg"),
        width=252,
        prefix="LINKEDIN:",
        highlight="SAYANTAN PACHAL",
        accent="#60a5fa",
        bg_tint="#111d30",
        icon_svg=(
            f'<rect x="15" y="12" width="14" height="14" rx="2.5" fill="none" stroke="{theme.SILVER}" stroke-width="1.2" />'
            f'<text x="22" y="23" text-anchor="middle" font-family="{theme.FONT_SANS}" font-size="10" font-weight="700" fill="{theme.SILVER}">in</text>'
        ),
    )
    _build_pill_button(
        os.path.join("assets", "btn-email.svg"),
        width=204,
        prefix="EMAIL:",
        highlight="CONTACT ME",
        accent=theme.EMERALD,
        bg_tint="#0f2123",
        icon_svg=(
            f'<rect x="14" y="13" width="16" height="12" rx="2" fill="none" stroke="{theme.SILVER}" stroke-width="1.2" />'
            f'<polyline points="14,14.5 22,20 30,14.5" fill="none" stroke="{theme.SILVER}" stroke-width="1.2" />'
        ),
    )


def main() -> None:
    build_profile_svg()
    build_tech_stack_svg()
    build_taskbar_buttons()
    print("Generated assets/profile.svg (with embedded homeIntroPicture.jpg & exact Sp logo), tech-stack.svg, and taskbar buttons.")


if __name__ == "__main__":
    main()
