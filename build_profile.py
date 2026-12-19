"""Generate paired dark/light profile.exe, tech-stack, and taskbar button SVGs.

Outputs in assets/:
- profile-dark.svg & profile-light.svg (dot-matrix portrait <-> fine dotted Sp logo morph)
- tech-stack-dark.svg & tech-stack-light.svg (15 monochrome vector brand logo icons)
- btn-portfolio-{dark,light}.svg
- btn-linkedin-{dark,light}.svg
- btn-email-{dark,light}.svg
"""

from __future__ import annotations

import math
import os
from typing import List, Tuple

import theme

PORTRAIT_CANDIDATES = (
    "Cinematic Chiaroscuro Portrait.png",
    os.path.join("assets", "portrait.png"),
    os.path.join("assets", "portrait.jpg"),
    "homeIntroPicture.jpg",
)


def find_portrait_path() -> str:
    for candidate in PORTRAIT_CANDIDATES:
        if os.path.isfile(candidate):
            return candidate
    raise FileNotFoundError(
        f"No portrait image found. Checked: {', '.join(PORTRAIT_CANDIDATES)}"
    )


# Exact row data & y baselines (21px step, strictly increasing, no overlap/clipping)
SPEC_ROWS: List[Tuple[int, str, str]] = [
    (162, "Subject", "Sayantan Pachal"),
    (183, "Role", "CSE Student | Full-Stack Developer | AI Enthusiast"),
    (204, "Origin", "Howrah, West Bengal, India"),
    (225, "Education", "B.Tech CSE, B. P. Poddar Institute (BPPIMT), Kolkata"),
    (246, "Status", "Building Full-Stack + AI Systems | Scaling ORION"),
    (267, "", "Open to Internship Opportunities"),
    (288, "Organization", "Founder + Core Architect, ORION"),
    (312, "ToolChain", "React, Node.js, Express, Three.js, Tailwind, Git"),
    (333, "", "VS Code, Vercel, Render, Firebase, MongoDB, FastAPI"),
    (354, "Core.Lang", "Java, C++, Python, JavaScript, TypeScript, C"),
    (375, "Core.Frontend", "React.js, Three.js, R3F, Tailwind CSS, HTML5"),
    (396, "Core.Backend", "Node.js, Express.js, FastAPI, Flask, Apps Script"),
    (417, "Core.Database", "MongoDB Atlas, Firebase Firestore, Google Sheets"),
    (438, "Core.Infra", "Git, GitHub, Vercel, Render, Cloudinary"),
]

CONTACT_ROWS: List[Tuple[int, str, str, str]] = [
    (486, "Grid.Mail", "mailto:pachalsayantan@gmail.com", "mailto:pachalsayantan@gmail.com"),
    (507, "Grid.Portfolio", "https://www.sayantanpachal.me", "https://www.sayantanpachal.me"),
    (528, "Grid.LinkedIn", "https://www.linkedin.com/in/sayantan-pachal/", "https://www.linkedin.com/in/sayantan-pachal/"),
    (549, "Grid.GitHub", "https://github.com/sayantan-pachal", "https://github.com/sayantan-pachal"),
    (570, "Grid.Instagram", "https://www.instagram.com/sayantan_pachal/", "https://www.instagram.com/sayantan_pachal/"),
]

LOGO_PNG_PATH = "logo.png"
VIEW_X, VIEW_Y, VIEW_W, VIEW_H = 36.0, 84.0, 400.0, 512.0
VIEW_CX, VIEW_CY = VIEW_X + VIEW_W / 2.0, VIEW_Y + VIEW_H / 2.0
LOGO_CY = 322.0
CYCLE_DUR = "24s"


def _lerp_rgb(
    c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float
) -> Tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


def _rgb_hex(rgb: Tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def _hex_to_rgb(hx: str) -> Tuple[int, int, int]:
    h = hx.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _blend_hex(
    bg: Tuple[int, int, int], fg: Tuple[int, int, int], alpha: float
) -> str:
    return _rgb_hex(_lerp_rgb(bg, fg, alpha))


def _sample_portrait_dots(
    image_path: str,
    mode: str = "dark",
    cols: int = 48,
    rows: int = 62,
) -> List[Tuple[float, float, float, str]]:
    """Exact reference halftone dot-matrix sampler (48x62, flat-top light vignette).

    Pre-blends opacity onto tile_bg so each dot stays visually identical to the
    reference render without needing extra per-dot opacity animations.
    Returns list of (cx, cy, r, hex_color).
    """
    from PIL import Image, ImageEnhance, ImageOps

    x, y, w, h = VIEW_X, VIEW_Y, VIEW_W, VIEW_H

    with Image.open(image_path) as img:
        img = ImageOps.exif_transpose(img).convert("L")
        iw, ih = img.size
        target_ratio = w / h
        if iw / ih > target_ratio:
            new_w = int(ih * target_ratio)
            left = (iw - new_w) // 2
            img = img.crop((left, 0, left + new_w, ih))
        else:
            new_h = int(iw / target_ratio)
            top = int((ih - new_h) * 0.22)
            img = img.crop((0, top, iw, min(ih, top + new_h)))

        img = ImageEnhance.Contrast(img).enhance(1.35)
        img = img.resize((cols, rows), Image.Resampling.LANCZOS)
        pixels = list(
            img.get_flattened_data()
            if hasattr(img, "get_flattened_data")
            else img.getdata()
        )

    cell_x = w / cols
    cell_y = h / rows
    t = theme.get_theme(mode)
    bg_rgb = _hex_to_rgb(t.tile_bg)

    if mode == "dark":
        c0, c1, c2 = (8, 145, 178), (34, 211, 238), (52, 211, 153)
    else:
        c0, c1, c2 = (51, 65, 85), (2, 132, 199), (13, 148, 136)

    dots: List[Tuple[float, float, float, str]] = []
    for row in range(rows):
        ny = row / max(1, rows - 1)
        for col in range(cols):
            nx = col / max(1, cols - 1)
            lum = pixels[row * cols + col] / 255.0
            if mode == "dark":
                val = lum
            else:
                # Flat-top oval vignette: full contrast across face, soft fade on corners
                dx = (nx - 0.50) * 1.92
                dy = (ny - 0.45) * 1.65
                vig = max(
                    0.0,
                    min(1.0, 1.0 - max(0.0, (dx * dx + dy * dy) ** 0.5 - 0.52) / 0.48),
                )
                val = (1.0 - lum) * vig
            if val < 0.14:
                continue

            norm = (val - 0.14) / 0.86
            r = 0.9 + (norm ** 0.92) * 2.4
            cx = x + (col + 0.5) * cell_x
            cy = y + (row + 0.5) * cell_y

            fg = (
                _lerp_rgb(c0, c1, norm * 2.0)
                if norm < 0.5
                else _lerp_rgb(c1, c2, (norm - 0.5) * 2.0)
            )
            opacity = 0.32 + norm * 0.63
            color = _blend_hex(bg_rgb, fg, opacity)
            dots.append((cx, cy, r, color))

    return dots


def _sample_logo_dots(
    target_n: int,
    logo_path: str = LOGO_PNG_PATH,
    mode: str = "dark",
) -> List[Tuple[float, float, float, str]]:
    """Sample `target_n` fine, uniform-grid colored dots from logo.png.

    Auto-matches grid density to `target_n` (preventing moire gaps) and scales
    dot radius cleanly to the cell pitch with boosted contrast on light mode.
    """
    from PIL import Image

    if not os.path.isfile(logo_path):
        raise FileNotFoundError(
            f"Required rasterized logo file not found: {logo_path}. "
            "Place transparent logo.png (~800x672) in the repo root."
        )

    fit_w, fit_h = 356.0, 298.0
    with Image.open(logo_path) as img:
        rgba = img.convert("RGBA")
        bbox = rgba.getbbox()
        if bbox:
            rgba = rgba.crop(bbox)
        bw, bh = rgba.size
        scale = min(fit_w / bw, fit_h / bh)
        draw_w = bw * scale
        draw_h = bh * scale
        fit_x = VIEW_CX - draw_w / 2.0
        fit_y = LOGO_CY - draw_h / 2.0
        aspect = draw_w / draw_h

        def sample_at_cols(cols: int) -> Tuple[List[Tuple[float, float, float, str]], float]:
            rows = max(1, int(round(cols / aspect)))
            resized = rgba.resize((cols, rows), Image.Resampling.LANCZOS)
            pixels = list(
                resized.get_flattened_data()
                if hasattr(resized, "get_flattened_data")
                else resized.getdata()
            )
            cell_x = draw_w / cols
            cell_y = draw_h / rows
            pitch = min(cell_x, cell_y)

            # Fine crisp radius proportional to grid spacing (~39-41% of pitch)
            base_r = max(1.35, min(2.35, pitch * (0.41 if mode == "light" else 0.38)))
            accent_r = min(2.55, base_r * 1.08)

            pts: List[Tuple[float, float, float, str]] = []
            for row in range(rows):
                for col in range(cols):
                    rv, gv, bv, av = pixels[row * cols + col]
                    if av < 80:
                        continue
                    # Carve dark #050b14 Sp serif lettering out as crisp negative space
                    if max(rv, gv, bv) < 95:
                        continue

                    is_warm = rv > 165 and bv < 120
                    if mode == "light":
                        if is_warm:
                            # Deepen yellow/gold into crisp amber-orange on #F8FAFC
                            rv = int(rv * 0.85)
                            gv = int(gv * 0.62)
                            bv = int(bv * 0.35)
                        else:
                            # Deepen cyan/emerald stops for strong light-mode visibility
                            rv = int(rv * 0.72)
                            gv = int(gv * 0.75)
                            bv = int(bv * 0.80)

                    cx = fit_x + (col + 0.5) * cell_x
                    cy = fit_y + (row + 0.5) * cell_y
                    dist_norm = math.hypot((cx - VIEW_CX) / 150.0, (cy - LOGO_CY) / 112.0)
                    dot_r = accent_r if (is_warm or dist_norm > 0.94) else base_r
                    pts.append((cx, cy, dot_r, f"#{rv:02x}{gv:02x}{bv:02x}"))
            return pts, pitch

        # Find the tightest integer grid that yields >= target_n dots (avoids moire holes)
        cols = max(34, int(round(math.sqrt(target_n * aspect / 0.54))))
        best_pts, _ = sample_at_cols(cols)

        while len(best_pts) < target_n and cols < 110:
            cols += 1
            best_pts, _ = sample_at_cols(cols)

        while cols > 32:
            smaller_pts, _ = sample_at_cols(cols - 1)
            if len(smaller_pts) >= target_n:
                cols -= 1
                best_pts = smaller_pts
            else:
                break

    if not best_pts:
        raise RuntimeError(f"No usable opaque logo pixels found in {logo_path}.")

    if len(best_pts) == target_n:
        return best_pts
    if len(best_pts) > target_n:
        step = len(best_pts) / target_n
        return [best_pts[int(i * step)] for i in range(target_n)]

    result = list(best_pts)
    while len(result) < target_n:
        result.append(best_pts[len(result) % len(best_pts)])
    return result[:target_n]


def _spatial_sort(
    dots: List[Tuple[float, float, float, str]]
) -> List[Tuple[float, float, float, str]]:
    """Sort dots into 24 polar-angle bands for sweeping cohesive morph motion."""
    def key(d: Tuple[float, float, float, str]) -> Tuple[int, float]:
        cx, cy = d[0], d[1]
        ang = math.atan2(cy - VIEW_CY, cx - VIEW_CX)
        band = int(((ang + math.pi) / (2.0 * math.pi)) * 24.0)
        dist = math.hypot(cx - VIEW_CX, cy - VIEW_CY)
        return (band, dist)

    return sorted(dots, key=key)


def _fmt1(v: float) -> str:
    """Compact 1-decimal coordinate formatting (keeps 48x62 grid razor-straight)."""
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def _fmt_kt(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s[1:] if s.startswith("0.") else (s or "0")


def _build_morph_circles(
    portrait_dots: List[Tuple[float, float, float, str]],
    logo_dots: List[Tuple[float, float, float, str]],
) -> str:
    """Emit shared `<circle>` elements with a calm 24s SMIL morph cycle.

    Holds ~9s on portrait, morphs in ~1.9s, holds ~9s on Sp logo, morphs back in ~1.9s.
    """
    p_sorted = _spatial_sort(portrait_dots)
    l_sorted = _spatial_sort(logo_dots)
    n = min(len(p_sorted), len(l_sorted))
    max_dist = math.hypot(VIEW_W * 0.5, VIEW_H * 0.5)
    splines = "0 0 1 1;.45 0 .2 1;0 0 1 1;.45 0 .2 1;0 0 1 1"

    lines: List[str] = []
    for i in range(n):
        px, py, pr, pc = p_sorted[i]
        lx, ly, lr, lc = l_sorted[i]

        # Same ~0.72s radial wave sweep scaled to the 24s cycle (d in [0.00, 0.03])
        dist_norm = min(1.0, math.hypot(px - VIEW_CX, py - VIEW_CY) / max_dist)
        d = round(dist_norm * 0.03, 2)
        kt = f"0;{_fmt_kt(0.36 + d)};{_fmt_kt(0.44 + d)};{_fmt_kt(0.84 + d)};{_fmt_kt(0.92 + d)};1"

        pxs, pys = _fmt1(px), _fmt1(py)
        dxs, dys = _fmt1(lx - px), _fmt1(ly - py)
        prs, lrs = _fmt1(pr), _fmt1(lr)

        anim_r = (
            f'<animate attributeName="r" values="{prs};{prs};{lrs};{lrs};{prs};{prs}" keyTimes="{kt}" dur="{CYCLE_DUR}" repeatCount="indefinite"/>'
            if abs(pr - lr) >= 0.15
            else ""
        )
        anim_fill = (
            f'<animate attributeName="fill" values="{pc};{pc};{lc};{lc};{pc};{pc}" keyTimes="{kt}" dur="{CYCLE_DUR}" repeatCount="indefinite"/>'
            if pc != lc
            else ""
        )
        lines.append(
            f'<circle cx="{pxs}" cy="{pys}" r="{prs}" fill="{pc}">'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;0 0;{dxs} {dys};{dxs} {dys};0 0;0 0" keyTimes="{kt}" calcMode="spline" keySplines="{splines}" dur="{CYCLE_DUR}" repeatCount="indefinite"/>'
            f"{anim_r}"
            f"{anim_fill}"
            f"</circle>"
        )

    return "\n".join(lines)


def build_profile_svg(output_path: str, mode: str = "dark") -> Tuple[int, float, float, float]:
    t = theme.get_theme(mode)
    width, height = 1180, 630
    u = f"profile-{t.mode}"

    portrait_path = find_portrait_path()
    portrait_dots = _sample_portrait_dots(portrait_path, mode=t.mode, cols=48, rows=62)
    logo_dots = _sample_logo_dots(
        target_n=len(portrait_dots), logo_path=LOGO_PNG_PATH, mode=t.mode
    )
    morph_circles_svg = _build_morph_circles(portrait_dots, logo_dots)

    spec_lines = [
        theme.dotted_leader_row(470, 1125, y, k, v, font_size=13.5, mode=t.mode)
        for y, k, v in SPEC_ROWS
    ]
    contact_lines = [
        theme.dotted_leader_row(470, 1125, y, k, v, font_size=13.5, mode=t.mode, href=href)
        for y, k, v, href in CONTACT_ROWS
    ]

    pill_bg = "rgba(37,99,235,0.22)" if t.mode == "dark" else "rgba(2,132,199,0.12)"
    pill_stroke = "rgba(96,165,250,0.35)" if t.mode == "dark" else "rgba(2,132,199,0.38)"
    pill_text = "#60A5FA" if t.mode == "dark" else "#0369A1"
    badge_bg = "rgba(4,7,15,0.84)" if t.mode == "dark" else "rgba(255,255,255,0.92)"
    badge_stroke = "rgba(34,211,238,0.45)" if t.mode == "dark" else "rgba(2,132,199,0.42)"

    content = f"""  <defs>
    <clipPath id="{u}-visualClip">
      <rect x="36" y="84" width="400" height="512" rx="10" />
    </clipPath>
  </defs>

    <!-- Left Panel: VISUAL.MAP -->
    <text x="38" y="74" font-size="10" letter-spacing="3" fill="{t.text_muted}">VISUAL.MAP</text>
    <rect x="36" y="84" width="400" height="512" rx="10" fill="{t.tile_bg}" stroke="{t.cyan}" stroke-opacity="0.38" stroke-width="1.2" />

    <g clip-path="url(#{u}-visualClip)">
      <!-- Subtle Blueprint Grid -->
      <g stroke="{t.grid_line}" stroke-width="1">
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

      <!-- Shared Dot-Rearrangement Morph Pool (Portrait <-> Sp Logo, No Scanline) -->
      {morph_circles_svg}

      <!-- Synced Bottom Caption Pills (24s cycle matching morph) -->
      <g opacity="1">
        <animate attributeName="opacity" values="1;1;0;0;1;1" keyTimes="0;0.37;0.43;0.85;0.91;1" dur="{CYCLE_DUR}" repeatCount="indefinite" />
        <rect x="48" y="556" width="192" height="24" rx="4" fill="{badge_bg}" stroke="{badge_stroke}" stroke-width="1" />
        <text x="60" y="572" font-size="10" letter-spacing="2" fill="{t.cyan}">ID // SAYANTAN.PACHAL</text>
      </g>
      <g opacity="0">
        <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;0.41;0.47;0.84;0.90;1" dur="{CYCLE_DUR}" repeatCount="indefinite" />
        <rect x="132" y="556" width="208" height="24" rx="4" fill="{badge_bg}" stroke="{t.emerald}" stroke-opacity="0.45" stroke-width="1" />
        <text x="236" y="572" text-anchor="middle" font-size="10" letter-spacing="2.2" fill="{t.emerald}">ORION // CORE.IDENTITY</text>
      </g>
    </g>

    <!-- Corner HUD Brackets -->
    <g fill="none" stroke="{t.cyan}" stroke-width="2" opacity="0.82">
      <path d="M 50 84 L 36 84 L 36 98" />
      <path d="M 422 84 L 436 84 L 436 98" />
      <path d="M 50 596 L 36 596 L 36 582" />
      <path d="M 422 596 L 436 596 L 436 582" />
    </g>

    <!-- Right Panel: SYSTEM.INFO Header -->
{theme.section_header(470, 106, "SYSTEM.INFO", right_x=1125, status_label="LIVE", mode=t.mode)}
    <line x1="572" y1="102" x2="1055" y2="102" stroke="{t.divider}" />

    <!-- Email Highlight Pill -->
    <a href="mailto:pachalsayantan@gmail.com" target="_blank">
      <rect x="470" y="122" width="225" height="22" rx="4" fill="{pill_bg}" stroke="{pill_stroke}" stroke-width="1" />
      <text x="479" y="137" font-size="13.5" font-weight="700" fill="{pill_text}">pachalsayantan@gmail.com</text>
    </a>
    <line x1="705" y1="133" x2="1125" y2="133" stroke="{t.divider}" />

    <!-- Spec Rows -->
{chr(10).join(spec_lines)}

    <!-- Contact Section Divider -->
    <text x="470" y="464" font-size="13.5" fill="{t.text_secondary}">- Contact</text>
    <line x1="554" y1="460" x2="1125" y2="460" stroke="{t.divider}" stroke-width="1" />

    <!-- Contact Grid Rows -->
{chr(10).join(contact_lines)}

    <!-- Footer Prompt -->
    <text x="470" y="598" font-size="13.5" fill="{t.text_secondary}">&#x25B8; More about me and projects below in README &#x2193; <tspan fill="{t.cyan}">&#x2588;<animate attributeName="fill-opacity" values="1;0;1" dur="1s" repeatCount="indefinite" /></tspan></text>"""

    svg = theme.window_frame(
        uid="profile",
        width=width,
        height=height,
        title="profile.exe",
        content=content,
        bar_h=46,
        rx=16,
        aria_label=f"Sayantan Pachal — profile.exe ({t.mode})",
        animated_border=True,
        mode=t.mode,
    )
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)

    max_pr = max(d[2] for d in portrait_dots)
    max_lr = max(d[2] for d in logo_dots)
    size_kb = os.path.getsize(output_path) / 1024.0
    return (len(portrait_dots), max_pr, max_lr, size_kb)


# 15 crisp pure-vector monochrome brand marks (all inline <path>/<g>, viewBox 0 0 24 24, zero font drift)
BRAND_ICONS: List[Tuple[str, str]] = [
    ("Java", '<path d="M8.85 18.08s-.89.52.63.69c1.85.21 2.79.18 4.82-.2 0 0 .53.34 1.28.63-4.56 1.95-10.31-.11-6.73-1.12zm-.56-2.55s-1 .74.53.9c1.97.2 3.53.22 6.23-.3 0 0 .37.38.96.59-5.51 1.61-11.65.13-7.72-1.19zm4.1-4.3c1.13 1.3-.3 2.47-.3 2.47s2.86-1.48 1.55-3.33c-1.23-1.72-2.17-2.58 2.93-5.53 0 0-8.01 2-4.18 6.39zm6.27 8.46s.66.54-.73.96c-2.63.8-10.94 1.04-13.26.03-.83-.36.73-.86 1.22-.97.51-.11.8-.09.8-.09-.92-.65-5.97 1.27-2.56 1.82 9.28 1.5 16.92-.68 14.53-1.75zM9.28 12.88s-4.24 1.01-1.5 1.37c1.16.15 3.47.12 5.62-.06 1.76-.15 3.52-.46 3.52-.46s-.62.26-1.07.57c-4.32 1.14-12.66.61-10.26-.56 2.03-.98 3.69-.86 3.69-.86zm7.63 4.24c4.39-2.28 2.36-4.47.94-4.18-.35.07-.5.14-.5.14s.13-.2.38-.29c2.81-.99 4.97 2.91-.91 4.46 0 0 .07-.06.09-.13zM14.37 2s2.43 2.43-2.3 6.17c-3.79 3-.86 4.71-.01 6.66-2.21-1.99-3.83-3.75-2.74-5.38 1.6-2.4 6.02-3.56 5.05-7.45zM9.72 21.85c4.22.27 10.69-.15 10.84-2.14 0 0-.29.75-3.48 1.35-3.6.68-8.03.6-10.66.16 0 0 .54.45 3.3.63z"/>'),
    ("C", '<path d="M12 2.2L3.5 7.1v9.8L12 21.8l8.5-4.9V7.1L12 2.2zm0 4.4c2.1 0 3.9 1.2 4.8 3l-2.3 1.3c-.4-.9-1.4-1.6-2.5-1.6-1.5 0-2.8 1.2-2.8 2.7s1.3 2.7 2.8 2.7c1.1 0 2.1-.6 2.5-1.6l2.3 1.3c-.9 1.8-2.7 3-4.8 3-3 0-5.5-2.4-5.5-5.4S9 6.6 12 6.6z"/>'),
    ("C++", '<path fill-rule="evenodd" d="M12 2.2L3.5 7.1v9.8L12 21.8l8.5-4.9V7.1L12 2.2zM13.72 9.04A4.6 4.6 0 1 0 13.72 14.96L11.89 13.41A2.2 2.2 0 1 1 11.89 10.59zM14.58 10.65h0.84v0.93h0.93v0.84h-0.93v0.93h-0.84v-0.93h-0.93v-0.84h0.93zM17.78 10.65h0.84v0.93h0.93v0.84h-0.93v0.93h-0.84v-0.93h-0.93v-0.84h0.93z"/>'),
    ("Python", '<path d="M11.9 2C6.8 2 7.1 4.2 7.1 4.2v2.3h4.9v.7H5.1S2 6.8 2 11.9c0 5.1 2.7 4.9 2.7 4.9h1.6v-2.4s-.1-2.7 2.7-2.7h4.6s2.6.1 2.6-2.6V4.6S16.6 2 11.9 2zM9.4 3.6a.9.9 0 110 1.8.9.9 0 010-1.8zM12.1 22c5.1 0 4.8-2.2 4.8-2.2v-2.3h-4.9v-.7h6.9s3.1.4 3.1-4.7c0-5.1-2.7-4.9-2.7-4.9h-1.6v2.4s.1 2.7-2.7 2.7h-4.6s-2.6-.1-2.6 2.6v4.5S7.4 22 12.1 22zm2.5-1.6a.9.9 0 110-1.8.9.9 0 010 1.8z"/>'),
    ("JavaScript", '<rect x="3" y="3" width="18" height="18" rx="2.4"/><path d="M11.6 11.4v5.1c0 1.3-.8 2-2 2-.8 0-1.4-.3-1.8-.9 M18.2 12.8c-.4-.8-1.1-1.3-2.1-1.3-1.2 0-2 .6-2 1.6 0 1 .7 1.4 2 1.8l.5.2c1.3.4 1.9 1 1.9 2 0 1.2-1 2-2.4 2-1.3 0-2.2-.6-2.7-1.4" fill="none" stroke="{JS_CUTOUT}" stroke-width="1.85" stroke-linecap="round"/>'),
    ("TypeScript", '<path d="M5.4 3h13.2A2.4 2.4 0 0121 5.4v13.2a2.4 2.4 0 01-2.4 2.4H5.4A2.4 2.4 0 013 18.6V5.4A2.4 2.4 0 015.4 3zm5.8 8.7h2.4v-1.8H6.9v1.8h2.4V18h1.9v-6.3zm3.2 4.8c.4.8 1.3 1.6 3.1 1.6 1.9 0 3.1-1 3.1-2.6 0-1.5-.9-2.2-2.7-2.9l-.6-.2c-.9-.4-1.3-.6-1.3-1.1 0-.4.4-.8 1.1-.8.7 0 1.1.3 1.5.8l1.5-.9c-.6-1-1.6-1.5-3-1.5-1.8 0-3 1-3 2.5 0 1.4.8 2.2 2.5 2.9l.6.2c1 .4 1.4.7 1.4 1.2 0 .5-.5.9-1.3.9-1 0-1.6-.4-2-1.1l-1.4 1z"/>'),
    ("React", '<circle cx="12" cy="12" r="2.1"/><ellipse cx="12" cy="12" rx="9.5" ry="3.8" fill="none" stroke="currentColor" stroke-width="1.45"/><ellipse cx="12" cy="12" rx="9.5" ry="3.8" transform="rotate(60 12 12)" fill="none" stroke="currentColor" stroke-width="1.45"/><ellipse cx="12" cy="12" rx="9.5" ry="3.8" transform="rotate(120 12 12)" fill="none" stroke="currentColor" stroke-width="1.45"/>'),
    ("Three.js", '<path d="M4 4.2L20.4 9L8.2 20.6Z M9.5 5.8L5.4 9.7 M14.9 7.4L6.8 15.1 M9.5 5.8L12.3 16.7 M14.9 7.4L16.3 12.9 M5.4 9.7L16.3 12.9 M6.8 15.1L12.3 16.7" fill="none" stroke="currentColor" stroke-width="1.25" stroke-linejoin="round"/>'),
    ("Node.js", '<path d="M12 2.4L20.3 7.2v9.6L12 21.6l-8.3-4.8V7.2L12 2.4z M10.4 9.0v4.5c0 1.1-.7 1.7-1.6 1.7-.7 0-1.2-.3-1.5-.8 M16.3 10.2c-.3-.7-.9-1.1-1.8-1.1-1 0-1.7.5-1.7 1.3 0 .8.6 1.2 1.7 1.5l.4.1c1.1.3 1.7.8 1.7 1.7 0 1-.8 1.7-2.1 1.7-1.1 0-1.9-.5-2.3-1.2" fill="none" stroke="currentColor" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round"/>'),
    ("Express", '<path d="M10.5 12A3.8 3.8 0 1 0 9.6 14.4 M2.9 12H10.5 M13.5 8.5L20.5 15.5 M20.5 8.5L13.5 15.5" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>'),
    ("FastAPI", '<path d="M12 2a10 10 0 100 20 10 10 0 000-20zm-.8 16.2l.8-4.7H8.8L13 5.8l-.8 4.7h3.2l-4.2 7.7z"/>'),
    ("MongoDB", '<path d="M12 2c-.1.4-.3 1-.7 1.6-1.2 1.7-3.9 4.5-3.9 8.7 0 4.4 2.7 7.1 4.1 8.1l.2 1.6h.6l.2-1.6c1.4-1 4.1-3.7 4.1-8.1 0-4.2-2.7-7-3.9-8.7-.4-.6-.6-1.2-.7-1.6zm-.3 16.5V7.9c0-.4.6-.4.6 0v10.6c-.1.1-.3.2-.3.2s-.2-.1-.3-.2z"/>'),
    ("Firebase", '<g transform="translate(1.2,1.2) scale(0.9)"><path d="M3.89 15.672L6.255.461A.542.542 0 017.27.288l2.543 4.771zm16.794 3.692l-2.25-14a.54.54 0 00-.919-.295L3.316 19.365l7.856 4.427a1.621 1.621 0 001.588 0zM14.3 7.147l-1.82-3.482a.542.542 0 00-.96 0L3.53 17.984z"/></g>'),
    ("Git", '<path d="M21.6 11.2l-8.8-8.8c-.5-.5-1.2-.5-1.7 0L9.2 4.3l2.2 2.2c.5-.2 1.1-.1 1.5.3.4.4.5 1 .3 1.5l2.1 2.1c.5-.2 1.1-.1 1.5.3.6.6.6 1.5 0 2.1-.6.6-1.5.6-2.1 0-.4-.4-.5-1.1-.3-1.6l-2-2v5.2c.1.1.3.2.4.3.6.6.6 1.5 0 2.1-.6.6-1.5.6-2.1 0-.6-.6-.6-1.5 0-2.1.2-.2.4-.3.6-.4V9.1c-.2-.1-.4-.2-.6-.4-.4-.4-.5-1.1-.3-1.6L8.3 4.9 2.4 10.8c-.5.5-.5 1.2 0 1.7l8.8 8.8c.5.5 1.2.5 1.7 0l8.7-8.7c.5-.5.5-1.2 0-1.7z"/>'),
    ("GitHub", '<path d="M12 2C6.48 2 2 6.58 2 12.26c0 4.53 2.87 8.37 6.84 9.73.5.1.68-.22.68-.49 0-.24-.01-1.04-.01-1.89-2.78.62-3.37-1.21-3.37-1.21-.46-1.18-1.11-1.5-1.11-1.5-.91-.64.07-.62.07-.62 1 .07 1.53 1.05 1.53 1.05.9 1.57 2.35 1.12 2.92.85.09-.66.35-1.12.63-1.37-2.22-.26-4.55-1.14-4.55-5.08 0-1.12.39-2.03 1.03-2.75-.1-.26-.45-1.3.1-2.71 0 0 .84-.27 2.75 1.05a9.35 9.35 0 015 0c1.91-1.32 2.75-1.05 2.75-1.05.55 1.41.2 2.45.1 2.71.64.72 1.03 1.63 1.03 2.75 0 3.95-2.34 4.82-4.57 5.07.36.32.68.94.68 1.9 0 1.37-.01 2.47-.01 2.81 0 .27.18.6.69.49A10.22 10.22 0 0022 12.26C22 6.58 17.52 2 12 2z"/>'),
]


def build_tech_stack_svg(output_path: str, mode: str = "dark") -> None:
    t = theme.get_theme(mode)
    u = f"ts-{t.mode}"
    pill_w, pill_h, gap = 48, 46, 10
    icon_sz = 24
    total_w = len(BRAND_ICONS) * pill_w + (len(BRAND_ICONS) - 1) * gap + 24
    total_h = 58

    if t.mode == "dark":
        grad_top, grad_bot = "#162133", "#0e1624"
        border_col = "#2b3d57"
        bevel_col = "rgba(255,255,255,0.06)"
        icon_color = "#E2E8F0"
        js_cutout = "#121b2b"
    else:
        grad_top, grad_bot = "#ffffff", "#f1f5f9"
        border_col = "#cbd5e1"
        bevel_col = "rgba(255,255,255,0.85)"
        icon_color = "#1E293B"
        js_cutout = "#f8fafc"

    items: List[str] = []
    for i, (label, svg_body) in enumerate(BRAND_ICONS):
        x = 12 + i * (pill_w + gap)
        y = 6
        ix = x + (pill_w - icon_sz) / 2.0
        iy = y + (pill_h - icon_sz) / 2.0
        body = svg_body.replace("{JS_CUTOUT}", js_cutout)
        items.append(
            f"  <g>\n"
            f"    <title>{theme.esc(label)}</title>\n"
            f'    <rect x="{x}" y="{y}" width="{pill_w}" height="{pill_h}" rx="10" '
            f'fill="url(#{u}-pill)" stroke="{border_col}" stroke-width="1" />\n'
            f'    <rect x="{x + 1}" y="{y + 1}" width="{pill_w - 2}" height="{pill_h - 2}" rx="9" '
            f'fill="none" stroke="{bevel_col}" stroke-width="0.9" />\n'
            f'    <svg x="{ix:.1f}" y="{iy:.1f}" width="{icon_sz}" height="{icon_sz}" viewBox="0 0 24 24" '
            f'fill="{icon_color}" color="{icon_color}">{body}</svg>\n'
            f"  </g>"
        )

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" '
        f'viewBox="0 0 {total_w} {total_h}" role="img" aria-label="Tech Stack ({t.mode})">\n'
        f"  <defs>\n"
        f'    <linearGradient id="{u}-pill" x1="0" y1="0" x2="0" y2="1">\n'
        f'      <stop offset="0%" stop-color="{grad_top}" />\n'
        f'      <stop offset="100%" stop-color="{grad_bot}" />\n'
        f"    </linearGradient>\n"
        f"  </defs>\n"
        + "\n".join(items)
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
    mode: str = "dark",
) -> None:
    t = theme.get_theme(mode)
    height = 38
    inner_sheen = "0.05" if t.mode == "dark" else "0.60"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{theme.esc(prefix)} {theme.esc(highlight)}">
  <rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="8"
        fill="{bg_tint}" stroke="{accent}" stroke-opacity="0.48" stroke-width="1.15" />
  <rect x="1.5" y="1.5" width="{width - 3}" height="{height - 3}" rx="7"
        fill="none" stroke="#ffffff" stroke-opacity="{inner_sheen}" stroke-width="0.9" />
  {icon_svg}
  <text x="{width / 2 + 11:.1f}" y="23" text-anchor="middle" font-family="{theme.FONT_MONO}" font-size="11.5" letter-spacing="0.6">
    <tspan fill="{t.silver}" font-weight="600">{theme.esc(prefix)} </tspan>
    <tspan fill="{accent}" font-weight="700">{theme.esc(highlight)}</tspan>
  </text>
</svg>
"""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)


def build_taskbar_buttons(mode: str = "dark") -> None:
    t = theme.get_theme(mode)
    if t.mode == "dark":
        pf_bg, li_bg, em_bg = "#101d2b", "#111d30", "#0f2123"
        li_acc = "#60a5fa"
    else:
        pf_bg, li_bg, em_bg = "#f0f9ff", "#eff6ff", "#ecfdf5"
        li_acc = "#2563eb"

    _build_pill_button(
        os.path.join("assets", f"btn-portfolio-{t.mode}.svg"),
        width=286,
        prefix="PORTFOLIO:",
        highlight="SAYANTANPACHAL.ME",
        accent=t.cyan,
        bg_tint=pf_bg,
        icon_svg=f'<polygon points="22,12 29,25 15,25" fill="{t.silver}" />',
        mode=t.mode,
    )
    _build_pill_button(
        os.path.join("assets", f"btn-linkedin-{t.mode}.svg"),
        width=252,
        prefix="LINKEDIN:",
        highlight="SAYANTAN PACHAL",
        accent=li_acc,
        bg_tint=li_bg,
        icon_svg=(
            f'<rect x="15" y="12" width="14" height="14" rx="2.5" fill="none" stroke="{t.silver}" stroke-width="1.2" />'
            f'<text x="22" y="23" text-anchor="middle" font-family="{theme.FONT_SANS}" font-size="10" font-weight="700" fill="{t.silver}">in</text>'
        ),
        mode=t.mode,
    )
    _build_pill_button(
        os.path.join("assets", f"btn-email-{t.mode}.svg"),
        width=204,
        prefix="EMAIL:",
        highlight="CONTACT ME",
        accent=t.emerald,
        bg_tint=em_bg,
        icon_svg=(
            f'<rect x="14" y="13" width="16" height="12" rx="2" fill="none" stroke="{t.silver}" stroke-width="1.2" />'
            f'<polyline points="14,14.5 22,20 30,14.5" fill="none" stroke="{t.silver}" stroke-width="1.2" />'
        ),
        mode=t.mode,
    )


def main() -> None:
    for mode in ("dark", "light"):
        n, max_pr, max_lr, size_kb = build_profile_svg(
            os.path.join("assets", f"profile-{mode}.svg"), mode=mode
        )
        print(
            f"[profile-{mode}.svg] dots={n}, max_portrait_r={max_pr:.2f}px, "
            f"max_logo_r={max_lr:.2f}px, size={size_kb:.1f} KB"
        )
        build_tech_stack_svg(os.path.join("assets", f"tech-stack-{mode}.svg"), mode=mode)
        build_taskbar_buttons(mode=mode)
    print("Generated paired dark/light profile, tech-stack, and taskbar button SVGs.")


if __name__ == "__main__":
    main()
