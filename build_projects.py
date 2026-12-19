"""Generate paired dark/light projects.exe SVGs (2x2 grid) from projects.json."""

from __future__ import annotations

import base64
import json
import math
import mimetypes
import os
import urllib.request
from typing import List, Optional

import theme


def get_base64_image(image_source: str) -> Optional[str]:
    """Convert a local file path or URL into a Base64 data URI for GitHub's SVG proxy."""
    if not image_source:
        return None
    if image_source.startswith("data:image/"):
        return image_source
    try:
        if image_source.startswith("http://") or image_source.startswith("https://"):
            req = urllib.request.Request(image_source, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                raw_data = resp.read()
                content_type = resp.headers.get_content_type() or "image/png"
        else:
            if not os.path.exists(image_source):
                return None
            with open(image_source, "rb") as f:
                raw_data = f.read()
            content_type, _ = mimetypes.guess_type(image_source)
            if image_source.endswith(".svg"):
                content_type = "image/svg+xml"
            elif not content_type:
                content_type = "image/png"
        b64 = base64.b64encode(raw_data).decode("utf-8")
        return f"data:{content_type};base64,{b64}"
    except Exception as e:
        print(f"Warning: Could not load image '{image_source}': {e}")
        return None


def wrap_text(text: str, max_chars: int = 46) -> List[str]:
    """Wrap description text into at most 2 clean lines with ellipsis if truncated."""
    words = (text or "").split()
    lines: List[str] = []
    current = ""
    overflow = False

    for w in words:
        candidate = f"{current} {w}" if current else w
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if len(lines) == 1:
                overflow = True
                break
            lines.append(current)
            current = w
            if len(current) > max_chars:
                current = current[: max_chars - 3] + "..."
                overflow = True
                break

    if len(lines) < 2 and current:
        lines.append(current)

    if overflow and len(lines) >= 2:
        if not lines[1].endswith("..."):
            if len(lines[1]) > max_chars - 3:
                lines[1] = lines[1][: max_chars - 3].rstrip() + "..."
            else:
                lines[1] = lines[1].rstrip() + "..."

    while len(lines) < 2:
        lines.append("")
    return lines[:2]


def render_donut(cx: float, cy: float, langs: List[dict], accent_color: str, mode: str = "dark") -> str:
    """Generate crisp SVG ring gauge for primary language percentage."""
    t = theme.get_theme(mode)
    r = 25
    circ = 2 * math.pi * r
    track_col = "#1e293b" if t.mode == "dark" else "#e2e8f0"
    parts = [f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="none" stroke="{track_col}" stroke-width="4.5" />']
    top_pct = float(langs[0].get("percent", 0)) if langs else 0.0
    top_pct = max(0.0, min(100.0, top_pct))
    dash = (top_pct / 100.0) * circ
    if dash > 0:
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="none" stroke="{theme.esc(accent_color)}" '
            f'stroke-width="4.5" stroke-dasharray="{dash:.2f} {circ:.2f}" '
            f'stroke-linecap="round" transform="rotate(-90 {cx:.1f} {cy:.1f})" />'
        )
    parts.append(
        f'<text x="{cx:.1f}" y="{cy + 4.5:.1f}" text-anchor="middle" class="mono" '
        f'font-size="11.5" font-weight="700" fill="{t.text_primary}">{int(round(top_pct))}%</text>'
    )
    return "\n      ".join(parts)


def build_projects_svg(
    projects_path: str = "projects.json",
    output_path: Optional[str] = None,
    projects_data: Optional[List[dict]] = None,
    mode: str = "dark",
) -> None:
    t = theme.get_theme(mode)
    if output_path is None:
        output_path = os.path.join("assets", f"projects-{t.mode}.svg")

    if projects_data is None:
        with open(projects_path, "r", encoding="utf-8") as f:
            projects = json.load(f)
    else:
        projects = projects_data

    cols = 2
    rows = max(1, math.ceil(len(projects) / cols))
    card_w = 536
    card_h = 152
    gap_x = 18
    gap_y = 16
    start_x = 25
    start_y = 84
    total_w = 1140
    total_h = start_y + rows * card_h + max(0, rows - 1) * gap_y + 26

    cards_svg: List[str] = []
    for idx, proj in enumerate(projects):
        col = idx % cols
        row = idx // cols
        cx = start_x + col * (card_w + gap_x)
        cy = start_y + row * (card_h + gap_y)

        repo = theme.esc(proj.get("repo", "sayantan-pachal/project"))
        raw_title = str(proj.get("title", "Project"))
        title = theme.esc(raw_title)
        desc = str(proj.get("description", ""))
        tags = proj.get("tags", [])[:4]
        stars = theme.esc(proj.get("stars", 0))
        updated = theme.esc(proj.get("updated", "updated recently"))
        langs = proj.get("languages", [])[:3]

        line1, line2 = [theme.esc(l) for l in wrap_text(desc, max_chars=48)]

        badge_cx = cx + 38
        badge_cy = cy + 44
        icon_bg = theme.esc(proj.get("icon_bg", t.cyan))
        raw_icon_text = proj.get("icon_text") or raw_title[:2].upper()
        icon_text = theme.esc(str(raw_icon_text)[:3])
        img_uri = get_base64_image(proj.get("image", ""))
        if img_uri:
            clip_id = f"proj-icon-{t.mode}-{idx}"
            badge_svg = (
                f'<clipPath id="{clip_id}"><circle cx="{badge_cx}" cy="{badge_cy}" r="22" /></clipPath>'
                f'<circle cx="{badge_cx}" cy="{badge_cy}" r="23" fill="{t.inner_card_bg}" stroke="{icon_bg}" stroke-width="1.3" />'
                f'<image href="{theme.esc(img_uri)}" x="{badge_cx - 22}" y="{badge_cy - 22}" '
                f'width="44" height="44" preserveAspectRatio="xMidYMid slice" clip-path="url(#{clip_id})" />'
            )
        else:
            badge_svg = (
                f'<circle cx="{badge_cx}" cy="{badge_cy}" r="22" fill="{icon_bg}" fill-opacity="0.16" '
                f'stroke="{icon_bg}" stroke-opacity="0.65" stroke-width="1.3" />'
                f'<text x="{badge_cx}" y="{badge_cy + 5}" text-anchor="middle" class="sans" '
                f'font-size="14" font-weight="700" fill="{icon_bg}">{icon_text}</text>'
            )

        pills_svg: List[str] = []
        px = cx + 74
        py = cy + 90
        max_px = cx + card_w - 94
        for tag in tags:
            t_raw = str(tag)
            t_str = theme.esc(t_raw)
            pw = max(44.0, len(t_raw) * 6.8 + 18.0)
            if px + pw > max_px:
                break
            pills_svg.append(
                f'<rect x="{px:.1f}" y="{py}" width="{pw:.1f}" height="21" rx="10.5" '
                f'fill="{t.pill_bg}" stroke="{t.pill_border}" stroke-width="0.9" />'
                f'<text x="{px + pw / 2:.1f}" y="{py + 14}" text-anchor="middle" class="mono" '
                f'font-size="10" fill="{t.silver}">{t_str}</text>'
            )
            px += pw + 6

        ring_cx = cx + card_w - 48
        ring_cy = cy + 70
        display_ring_color = t.emerald if idx % 2 == 0 else t.cyan
        donut_svg = render_donut(ring_cx, ring_cy, langs, accent_color=display_ring_color, mode=t.mode) if langs else ""
        lang_hint = ""
        if langs:
            top_lang_name = theme.esc(str(langs[0].get("name", ""))[:10])
            lang_hint = (
                f'<text x="{ring_cx}" y="{ring_cy + 40}" text-anchor="middle" class="mono" '
                f'font-size="9.5" fill="{t.text_muted}">{top_lang_name}</text>'
            )

        cards_svg.append(f"""
    <!-- Card {idx + 1}: {title} -->
    <g>
      <rect x="{cx}" y="{cy}" width="{card_w}" height="{card_h}" rx="10"
            fill="{t.inner_card_bg}" stroke="{t.border_outer}" stroke-width="1.1" />
      <rect x="{cx + 1}" y="{cy + 1}" width="{card_w - 2}" height="{card_h - 2}" rx="9.5"
            fill="none" stroke="{t.inner_bevel}" stroke-width="0.8" />
      {badge_svg}
      <a href="https://github.com/{repo}" target="_blank" rel="noopener noreferrer">
        <text x="{cx + 74}" y="{cy + 36}" class="sans" font-size="15.5" font-weight="700" fill="{t.text_primary}">{title}</text>
      </a>
      <text x="{cx + 74}" y="{cy + 56}" class="mono" font-size="10.8" fill="{t.text_secondary}">{line1}</text>
      <text x="{cx + 74}" y="{cy + 72}" class="mono" font-size="10.8" fill="{t.text_secondary}">{line2}</text>
      {" ".join(pills_svg)}
      <text x="{cx + 74}" y="{cy + 132}" class="mono" font-size="10.5" fill="{t.text_muted}">
        <tspan fill="{t.amber}">&#x2605;</tspan> <tspan fill="{t.silver}" font-weight="600">{stars}</tspan> &#x2022; {updated}
      </text>
      {donut_svg}
      {lang_hint}
    </g>""")

    content = f"""{theme.section_header(25, 64, "PROJECTS.LIST", sub_text="--all", mode=t.mode)}
{"".join(cards_svg)}"""

    svg = theme.window_frame(
        uid="projects",
        width=total_w,
        height=total_h,
        title="projects.exe",
        content=content,
        aria_label=f"Sayantan Pachal — projects.exe ({t.mode})",
        mode=t.mode,
    )
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)


def main() -> None:
    for mode in ("dark", "light"):
        build_projects_svg(mode=mode)
    print("Generated paired dark/light projects SVGs.")


if __name__ == "__main__":
    main()
