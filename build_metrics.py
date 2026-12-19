"""Fetch live GitHub metrics via GraphQL and generate Windows glassmorphic `.exe` SVGs.

Generates:
- assets/stats.svg    (metrics.exe  — GITHUB.METRICS • LIVE)
- assets/streak.svg   (streak.exe   — STREAK.TELEMETRY • ACTIVE)
- assets/langs.svg    (langs.exe    — LANG.DISTRIBUTION • SYNCED)
- assets/activity.svg (activity.exe — CONTRIBUTION.CITY // SKYLINE • LIVE)

Preserves existing token precedence, HTTP 401 handling, fatal-vs-partial GraphQL
error reporting, and required-field validation.
"""

import json
import math
import os
import urllib.error
import urllib.request
import warnings
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

import theme

USERNAME = "sayantan-pachal"
TOKEN_ENV_VARS = ("GH_PAT", "METRICS_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")

# GraphQL Query (pullRequests and issues under user)
query = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, isFork: false, ownerAffiliations: OWNER) {
      totalCount
      nodes {
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    pullRequests(first: 1) { totalCount }
    issues(first: 1) { totalCount }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount date } }
      }
    }
  }
}
"""

<<<<<<< HEAD
=======
def fetch_public_star_count():
    total_stars = 0
    page = 1
    while True:
        req = urllib.request.Request(
            f"https://api.github.com/users/{USERNAME}/repos?type=owner&per_page=100&page={page}",
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "github-metrics-builder",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as response:
            repositories = json.loads(response.read().decode())
        if not isinstance(repositories, list):
            raise RuntimeError("GitHub REST API returned an invalid repository list.")
        total_stars += sum(
            repo.get("stargazers_count", 0)
            for repo in repositories
            if isinstance(repo, dict) and not repo.get("fork", False)
        )
        if len(repositories) < 100:
            return total_stars
        page += 1
>>>>>>> e30ea5e95da643adbfc30377504d52696c462e80

def fetch_data():
    token = None
    for env_var in TOKEN_ENV_VARS:
        token = os.environ.get(env_var)
        if token:
            break
    if not token:
        raise RuntimeError(
            "GitHub authentication token is missing. Configure the repository "
            "secret METRICS_TOKEN with a Personal Access Token."
        )

    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "github-metrics-builder",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        if error.code == 401:
            raise RuntimeError("GitHub rejected the authentication token (HTTP 401)") from error
        raise

    return parse_graphql_payload(payload)


def parse_graphql_payload(payload: dict) -> dict:
    """Validate GraphQL payload with fatal-vs-partial error handling."""
    errors = payload.get("errors") or []

    def format_error(error):
        extensions = error.get("extensions") or {}
        path = ".".join(str(part) for part in error.get("path", [])) or "<no path>"
        error_type = (
            error.get("type")
            or extensions.get("type")
            or extensions.get("code")
            or "unknown"
        )
        message = error.get("message", "Unknown GraphQL error")
        return f"path={path}, type={error_type}: {message}", str(error_type).upper(), message

    formatted_errors = [format_error(error) for error in errors]
    fatal_errors = [
        detail
        for detail, error_type, message in formatted_errors
        if error_type in {"BAD_CREDENTIALS", "UNAUTHENTICATED", "UNAUTHORIZED"}
        or "bad credentials" in message.lower()
        or "invalid token" in message.lower()
    ]
    if fatal_errors:
        raise RuntimeError(f"GitHub GraphQL authentication failed: {'; '.join(fatal_errors)}")

    data = payload.get("data")
    if not isinstance(data, dict) or not isinstance(data.get("user"), dict):
        details = "; ".join(item[0] for item in formatted_errors)
        suffix = f" GraphQL errors: {details}" if details else ""
        raise RuntimeError(f"GitHub GraphQL response did not contain required profile data.{suffix}")

    user = data["user"]
    required_paths = (
        ("repositories", "totalCount"),
        ("repositories", "nodes"),
        ("pullRequests", "totalCount"),
        ("issues", "totalCount"),
        ("contributionsCollection", "totalCommitContributions"),
        ("contributionsCollection", "restrictedContributionsCount"),
        ("contributionsCollection", "contributionCalendar", "totalContributions"),
        ("contributionsCollection", "contributionCalendar", "weeks"),
    )
    missing = []
    optional_nulls = []
    for path in required_paths:
        value = user
        for part in path:
            if not isinstance(value, dict) or part not in value or value[part] is None:
                missing.append(f"user.{'.'.join(path)}")
                break
            value = value[part]

    repositories = user.get("repositories")
    repo_nodes = repositories.get("nodes") if isinstance(repositories, dict) else None
    if isinstance(repo_nodes, list):
        for index, repo in enumerate(repo_nodes):
            if not isinstance(repo, dict):
                missing.append(f"user.repositories.nodes.{index}")
                continue
            languages = repo.get("languages")
            edges = languages.get("edges") if isinstance(languages, dict) else None
            if not isinstance(edges, list):
                missing.append(f"user.repositories.nodes.{index}.languages.edges")
                continue
            for edge_index, edge in enumerate(edges):
                node = edge.get("node") if isinstance(edge, dict) else None
                if (
                    not isinstance(edge, dict)
                    or edge.get("size") is None
                    or not isinstance(node, dict)
                    or node.get("name") is None
                ):
                    missing.append(
                        f"user.repositories.nodes.{index}.languages.edges.{edge_index}"
                    )
                elif node.get("color") is None:
                    optional_nulls.append(
                        f"user.repositories.nodes.{index}.languages.edges.{edge_index}.node.color"
                    )

    contributions = user.get("contributionsCollection")
    contribution_calendar = (
        contributions.get("contributionCalendar")
        if isinstance(contributions, dict)
        else None
    )
    weeks = contribution_calendar.get("weeks") if isinstance(contribution_calendar, dict) else None
    if isinstance(weeks, list):
        days = []
        for week_index, week in enumerate(weeks):
            week_days = week.get("contributionDays") if isinstance(week, dict) else None
            if not isinstance(week_days, list):
                missing.append(
                    f"user.contributionsCollection.contributionCalendar.weeks.{week_index}.contributionDays"
                )
                continue
            for day_index, day in enumerate(week_days):
                if (
                    not isinstance(day, dict)
                    or day.get("contributionCount") is None
                    or day.get("date") is None
                ):
                    missing.append(
                        f"user.contributionsCollection.contributionCalendar.weeks.{week_index}.contributionDays.{day_index}"
                    )
                else:
                    days.append(day)
        if not days:
            missing.append(
                "user.contributionsCollection.contributionCalendar.weeks.contributionDays"
            )

    if missing:
        details = "; ".join(item[0] for item in formatted_errors)
        suffix = f" GraphQL errors: {details}" if details else ""
        raise RuntimeError(
            "GitHub GraphQL response is missing required metrics data: "
            f"{', '.join(missing)}.{suffix}"
        )

    if formatted_errors or optional_nulls:
        details = [item[0] for item in formatted_errors]
        details.extend(f"path={path}, type=optional-null" for path in optional_nulls)
        warnings.warn(
            "GitHub GraphQL returned partial data; optional fields may be unavailable: "
            + "; ".join(details),
            RuntimeWarning,
            stacklevel=2,
        )
    return user, fetch_public_star_count()


def format_date_range(start_str: Optional[str], end_str: Optional[str]) -> str:
    if not start_str or not end_str:
        return "No streak yet"
    start = datetime.strptime(start_str, "%Y-%m-%d")
    end = datetime.strptime(end_str, "%Y-%m-%d")
    if start.year == end.year:
        return f"{start.strftime('%b %d')} - {end.strftime('%b %d, %Y')}"
    return f"{start.strftime('%b %Y')} - {end.strftime('%b %Y')}"

<<<<<<< HEAD

def compute_rank(stars: int, commits: int, prs: int, issues: int, repos: int) -> Tuple[str, str, float]:
    """Compute a transparent rank tier & ring fill fraction from live GitHub activity."""
    score = (
        stars * 4.0
        + commits * 0.14
        + prs * 1.4
        + issues * 1.0
        + repos * 1.2
    )
    if score >= 240:
        return "S+", "TOP 1%", 0.96
    if score >= 165:
        return "S", "TOP 5%", 0.90
    if score >= 115:
        return "A+", "TOP 10%", 0.84
    if score >= 75:
        return "A", "TOP 20%", 0.76
    if score >= 45:
        return "B+", "TOP 35%", 0.66
    if score >= 20:
        return "B", "TOP 50%", 0.56
    return "C+", "GROWING", 0.42


def render_metrics_svg(
    total_stars: int,
    total_commits: int,
    total_prs: int,
    total_issues: int,
    total_repos: int,
) -> str:
    width, height = 538, 196
    uid = "met"
    grade, rank_label, pct = compute_rank(
        total_stars, total_commits, total_prs, total_issues, total_repos
    )
    r = 34
    circ = 2 * math.pi * r
    dash = circ * pct

    rows = [
        ("Stars Earned:", f"{total_stars:,}"),
        ("Total Commits:", f"{total_commits:,}"),
        ("Pull Requests:", f"{total_prs:,}"),
        ("Issues Solved:", f"{total_issues:,}"),
        ("Public Repos:", f"{total_repos:,}"),
    ]
    rows_svg = []
    y = 104
    for label, val in rows:
        rows_svg.append(
            f'    <text x="26" y="{y}" class="mono" font-size="12" fill="{theme.TEXT_SECONDARY}">{theme.esc(label)}</text>'
            f'<text x="286" y="{y}" text-anchor="end" class="mono" font-size="12.5" font-weight="700" fill="{theme.TEXT_PRIMARY}">{theme.esc(val)}</text>'
        )
        y += 20

    cx, cy = 424, 118
    content = f"""{theme.section_header(26, 70, "GITHUB.METRICS", status_label="LIVE", status_color=theme.EMERALD)}
{chr(10).join(rows_svg)}
    <!-- Rank Gauge -->
    <g transform="translate({cx}, {cy})">
      <circle cx="0" cy="0" r="{r + 6}" fill="{theme.CYAN}" fill-opacity="0.06" />
      <circle cx="0" cy="0" r="{r}" fill="none" stroke="#1e293b" stroke-width="5.5" />
      <circle cx="0" cy="0" r="{r}" fill="none" stroke="url(#{uid}-accent)" stroke-width="5.5"
              stroke-dasharray="{dash:.1f} {circ:.1f}" stroke-linecap="round"
              transform="rotate(-90)" filter="url(#{uid}-softglow)" />
      <text x="0" y="9" text-anchor="middle" class="sans" font-size="25" font-weight="800" fill="{theme.TEXT_PRIMARY}">{theme.esc(grade)}</text>
    </g>
    <text x="{cx}" y="172" text-anchor="middle" class="mono" font-size="10" letter-spacing="1.2" fill="{theme.TEXT_SECONDARY}">RANK // {theme.esc(rank_label)}</text>"""

    return theme.window_frame(
        uid=uid,
        width=width,
        height=height,
        title="metrics.exe",
        content=content,
        aria_label="Sayantan Pachal — metrics.exe",
    )


def render_streak_svg(
    total_contribs: int,
    contrib_range: str,
    current_streak: int,
    longest_streak: int,
    longest_range: str,
) -> str:
    width, height = 538, 196
    uid = "strk"
    r = 25
    circ = 2 * math.pi * r
    ratio = min(1.0, current_streak / max(1, longest_streak, 7))
    dash = circ * max(0.18 if current_streak > 0 else 0.0, ratio)

    # Three inner framed stat blocks
    bx1, bx2, bx3 = 22, 192, 362
    bw, by, bh = 154, 86, 88

    content = f"""{theme.section_header(24, 70, "STREAK.TELEMETRY", status_label="ACTIVE", status_color=theme.EMERALD)}
    <!-- Block 1: Total Contributions -->
    <rect x="{bx1}" y="{by}" width="{bw}" height="{bh}" rx="9" fill="{theme.INNER_CARD_BG}" stroke="{theme.BORDER_OUTER}" stroke-width="1" />
    <text x="{bx1 + bw / 2:.1f}" y="{by + 22}" text-anchor="middle" class="mono" font-size="9.5" letter-spacing="1" fill="{theme.TEXT_SECONDARY}">TOTAL CONTRIB</text>
    <text x="{bx1 + bw / 2:.1f}" y="{by + 53}" text-anchor="middle" class="sans" font-size="24" font-weight="700" fill="{theme.TEXT_PRIMARY}">{total_contribs:,}</text>
    <text x="{bx1 + bw / 2:.1f}" y="{by + 74}" text-anchor="middle" class="mono" font-size="9.5" fill="{theme.TEXT_MUTED}">{theme.esc(contrib_range)}</text>

    <!-- Block 2: Current Streak -->
    <rect x="{bx2}" y="{by}" width="{bw}" height="{bh}" rx="9" fill="{theme.INNER_CARD_BG}" stroke="{theme.CYAN}" stroke-opacity="0.38" stroke-width="1" />
    <text x="{bx2 + bw / 2:.1f}" y="{by + 18}" text-anchor="middle" class="mono" font-size="9.5" letter-spacing="1" fill="{theme.TEXT_SECONDARY}">CURRENT STREAK</text>
    <g transform="translate({bx2 + bw / 2:.1f}, {by + 52})">
      <circle cx="0" cy="0" r="{r}" fill="none" stroke="#1e293b" stroke-width="4.5" />
      <circle cx="0" cy="0" r="{r}" fill="none" stroke="{theme.EMERALD}" stroke-width="4.5"
              stroke-dasharray="{dash:.1f} {circ:.1f}" stroke-linecap="round"
              transform="rotate(-90)" filter="url(#{uid}-softglow)" />
      <text x="0" y="7" text-anchor="middle" class="sans" font-size="21" font-weight="700" fill="{theme.TEXT_PRIMARY}">{current_streak}</text>
    </g>

    <!-- Block 3: Longest Streak -->
    <rect x="{bx3}" y="{by}" width="{bw}" height="{bh}" rx="9" fill="{theme.INNER_CARD_BG}" stroke="{theme.BORDER_OUTER}" stroke-width="1" />
    <text x="{bx3 + bw / 2:.1f}" y="{by + 22}" text-anchor="middle" class="mono" font-size="9.5" letter-spacing="1" fill="{theme.TEXT_SECONDARY}">LONGEST STREAK</text>
    <text x="{bx3 + bw / 2:.1f}" y="{by + 53}" text-anchor="middle" class="sans" font-size="24" font-weight="700" fill="{theme.TEXT_PRIMARY}">{longest_streak}</text>
    <text x="{bx3 + bw / 2:.1f}" y="{by + 74}" text-anchor="middle" class="mono" font-size="9" fill="{theme.TEXT_MUTED}">{theme.esc(longest_range)}</text>"""

    return theme.window_frame(
        uid=uid,
        width=width,
        height=height,
        title="streak.exe",
        content=content,
        aria_label="Sayantan Pachal — streak.exe",
    )


def render_langs_svg(sorted_langs: List[Tuple[str, dict]], total_size: int) -> str:
    width, height = 1100, 148
    uid = "lng"
    bar_x, bar_y, bar_w, bar_h = 26, 86, width - 52, 14

    segments = []
    legend = []
    curr_x = float(bar_x)
    lx = float(bar_x)
    for name, details in sorted_langs:
        pct = (details["size"] / total_size) * 100.0 if total_size > 0 else 0.0
        seg_w = (pct / 100.0) * bar_w
        color = details.get("color") or "#64748b"
        if seg_w > 0:
            segments.append(
                f'      <rect x="{curr_x:.1f}" y="{bar_y}" width="{max(1.5, seg_w):.1f}" '
                f'height="{bar_h}" fill="{theme.esc(color)}" />'
            )
            curr_x += seg_w

        pct_str = f"{pct:.1f}%" if pct >= 0.1 else "<0.1%"
        legend.append(
            f'    <circle cx="{lx + 5:.1f}" cy="121" r="4.2" fill="{theme.esc(color)}" />'
            f'<text x="{lx + 15:.1f}" y="125" class="mono" font-size="11.5">'
            f'<tspan fill="{theme.TEXT_PRIMARY}" font-weight="600">{theme.esc(name)} </tspan>'
            f'<tspan fill="{theme.TEXT_SECONDARY}">{pct_str}</tspan></text>'
        )
        lx += max(125.0, len(name) * 7.8 + 78.0)

    if not sorted_langs:
        legend.append(
            f'    <text x="{bar_x}" y="125" class="mono" font-size="11.5" fill="{theme.TEXT_MUTED}">No language data available</text>'
        )

    content = f"""  <defs>
    <clipPath id="lng-barclip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="7" />
    </clipPath>
  </defs>
{theme.section_header(26, 68, "LANG.DISTRIBUTION", status_label="SYNCED", status_color=theme.CYAN)}
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="7" fill="#172233" />
    <g clip-path="url(#lng-barclip)">
{chr(10).join(segments)}
    </g>
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="7"
          fill="none" stroke="rgba(255,255,255,0.08)" stroke-width="1" />
{chr(10).join(legend)}"""

    return theme.window_frame(
        uid=uid,
        width=width,
        height=height,
        title="langs.exe",
        content=content,
        aria_label="Sayantan Pachal — langs.exe",
    )


def _iso_color(level: int) -> Tuple[str, str, str]:
    """Return (top_face, left_face, right_face) hex colors for intensity level 0..4."""
    palette = {
        0: ("#152030", "#0f1824", "#0b121c"),
        1: ("#0e4a5e", "#0a3646", "#072834"),
        2: ("#0d7a8c", "#0a5c6b", "#07434f"),
        3: ("#18b9b5", "#118e8b", "#0b6968"),
        4: ("#3ef0cf", "#16b89e", "#0e8a77"),
    }
    return palette[max(0, min(4, level))]


def render_activity_svg(weeks: List[dict], total_contribs: int) -> str:
    """Render activity.exe: 3D isometric glowing cyan-emerald contribution cityscape."""
    width, height = 1100, 224
    uid = "act"

    num_weeks = max(1, len(weeks))
    max_count = 0
    week_totals: List[int] = []
    for week in weeks:
        wt = 0
        for day in week.get("contributionDays", []):
            c = int(day.get("contributionCount", 0))
            max_count = max(max_count, c)
            wt += c
        week_totals.append(wt)

    # Isometric grid geometry centered comfortably inside the window
    tile_w = 17.6
    tile_h = 8.8
    # Skew gently horizontally so 53 weeks span ~960px cleanly
    step_x = 17.6
    step_y = 7.4
    origin_x = 70.0
    origin_y = 122.0
    max_building_h = 62.0

    # Draw back-to-front (week 0..N-1, day 0..6) for proper isometric occlusion
    shapes: List[str] = []
    month_labels: List[Tuple[str, float]] = []
    seen_months = set()

    for wi, week in enumerate(weeks):
        days = week.get("contributionDays", [])
        if days:
            first_date = days[0].get("date", "")
            if len(first_date) >= 7:
                ym = first_date[:7]
                if ym not in seen_months:
                    seen_months.add(ym)
                    try:
                        ml = datetime.strptime(first_date, "%Y-%m-%d").strftime("%b")
                        mx = origin_x + wi * step_x + 3.5 * (tile_w * 0.42)
                        month_labels.append((ml, mx))
                    except ValueError:
                        pass

        for di, day in enumerate(days[:7]):
            count = int(day.get("contributionCount", 0))
            # Project (wi, di) onto slightly tilted isometric floor
            bx = origin_x + wi * step_x + (di - 3) * (tile_w * 0.36)
            by = origin_y + (di - 3) * step_y + math.sin(wi * 0.08) * 1.4

            if count <= 0:
                level = 0
                bh = 0.0
            else:
                ratio = count / max(1, max_count)
                if ratio <= 0.22:
                    level = 1
                elif ratio <= 0.48:
                    level = 2
                elif ratio <= 0.74:
                    level = 3
                else:
                    level = 4
                bh = 4.5 + (ratio ** 0.72) * max_building_h

            top_c, left_c, right_c = _iso_color(level)
            hw = tile_w * 0.40
            hh = tile_h * 0.36

            if bh <= 0.1:
                pts = (
                    f"{bx:.1f},{by - hh:.1f} "
                    f"{bx + hw:.1f},{by:.1f} "
                    f"{bx:.1f},{by + hh:.1f} "
                    f"{bx - hw:.1f},{by:.1f}"
                )
                shapes.append(
                    f'<polygon points="{pts}" fill="{top_c}" fill-opacity="0.72" '
                    f'stroke="#1c2a3e" stroke-width="0.45" />'
                )
            else:
                # Top face
                t_pts = (
                    f"{bx:.1f},{by - bh - hh:.1f} "
                    f"{bx + hw:.1f},{by - bh:.1f} "
                    f"{bx:.1f},{by - bh + hh:.1f} "
                    f"{bx - hw:.1f},{by - bh:.1f}"
                )
                # Left face
                l_pts = (
                    f"{bx - hw:.1f},{by - bh:.1f} "
                    f"{bx:.1f},{by - bh + hh:.1f} "
                    f"{bx:.1f},{by + hh:.1f} "
                    f"{bx - hw:.1f},{by:.1f}"
                )
                # Right face
                r_pts = (
                    f"{bx:.1f},{by - bh + hh:.1f} "
                    f"{bx + hw:.1f},{by - bh:.1f} "
                    f"{bx + hw:.1f},{by:.1f} "
                    f"{bx:.1f},{by + hh:.1f}"
                )
                shapes.append(
                    f'<polygon points="{l_pts}" fill="{left_c}" />'
                    f'<polygon points="{r_pts}" fill="{right_c}" />'
                    f'<polygon points="{t_pts}" fill="{top_c}" />'
                )

    # Trim month labels if more than 12 appear (rolling 53 weeks)
    if len(month_labels) > 12:
        month_labels = month_labels[-12:]
    months_svg = [
        f'    <text x="{mx:.1f}" y="176" text-anchor="middle" class="mono" font-size="10" fill="{theme.TEXT_MUTED}">{theme.esc(ml)}</text>'
        for ml, mx in month_labels
    ]

    # Less [5 swatches] More legend (bottom left)
    swatches = ["#152030", "#0e4a5e", "#0d7a8c", "#18b9b5", "#3ef0cf"]
    swatch_svg = []
    sx = 62
    for col in swatches:
        swatch_svg.append(
            f'<rect x="{sx}" y="191" width="10" height="10" rx="2" fill="{col}" stroke="#233247" stroke-width="0.6" />'
        )
        sx += 14

    # Mini weekly trend sparkline (bottom right)
    spark_w, spark_h = 84.0, 14.0
    spark_x, spark_y = width - 110.0, 190.0
    max_wt = max(1, max(week_totals) if week_totals else 1)
    spark_pts = []
    if len(week_totals) > 1:
        for i, wt in enumerate(week_totals):
            px = spark_x + (i / (len(week_totals) - 1)) * spark_w
            py = spark_y + spark_h - (wt / max_wt) * spark_h
            spark_pts.append(f"{px:.1f},{py:.1f}")
    else:
        spark_pts = [f"{spark_x:.1f},{spark_y + spark_h:.1f}", f"{spark_x + spark_w:.1f},{spark_y + spark_h:.1f}"]

    content = f"""{theme.section_header(26, 66, "CONTRIBUTION.CITY", sub_text="SKYLINE")}
    <text x="242" y="66" class="mono" font-size="11">{theme.status_pill("LIVE", theme.EMERALD)}</text>
    <!-- 3D Isometric Contribution Skyline -->
    <g>
      {chr(10).join(f"      {s}" for s in shapes)}
    </g>
    <!-- Dynamic Month Labels -->
{chr(10).join(months_svg)}
    <!-- Bottom Legend -->
    <text x="26" y="200" class="mono" font-size="10.5" fill="{theme.TEXT_MUTED}">Less</text>
    {"".join(swatch_svg)}
    <text x="137" y="200" class="mono" font-size="10.5" fill="{theme.TEXT_MUTED}">More</text>
    <!-- Annual Total + Mini Trend Sparkline -->
    <text x="{width - 124}" y="200" text-anchor="end" class="mono" font-size="11" fill="{theme.TEXT_SECONDARY}">{total_contribs:,} contributions in the last year</text>
    <polyline points="{' '.join(spark_pts)}" fill="none" stroke="{theme.EMERALD}" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round" opacity="0.88" />"""

    return theme.window_frame(
        uid=uid,
        width=width,
        height=height,
        title="activity.exe",
        content=content,
        aria_label="Sayantan Pachal — activity.exe",
    )


def build_svgs(data: Optional[dict] = None, output_dir: str = "assets") -> None:
    if data is None:
        data = fetch_data()

=======
def build_svgs():
    data, total_stars = fetch_data()
>>>>>>> e30ea5e95da643adbfc30377504d52696c462e80
    contribs = data["contributionsCollection"]
    repos = data["repositories"]["nodes"]

    # 1. PROCESS STATS
    total_commits = contribs["totalCommitContributions"] + contribs["restrictedContributionsCount"]
    total_prs = data["pullRequests"]["totalCount"]
    total_issues = data["issues"]["totalCount"]
    total_repos = data["repositories"]["totalCount"]

    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, "stats.svg"), "w", encoding="utf-8") as f:
        f.write(render_metrics_svg(total_stars, total_commits, total_prs, total_issues, total_repos))

    # 2. PROCESS STREAK
    cal = contribs["contributionCalendar"]["weeks"]
    days = [day for week in cal for day in week["contributionDays"]]
    total_contribs = contribs["contributionCalendar"]["totalContributions"]
    first_contrib_date = days[0]["date"] if days else None

    current_streak = 0
    longest_streak = 0
    temp_streak = 0
    longest_start = None
    longest_end = None
    temp_start = None
    today = str(datetime.now(timezone.utc).date())

    for day in days:
        if day["contributionCount"] > 0:
            if temp_streak == 0:
                temp_start = day["date"]
            temp_streak += 1
            if temp_streak > longest_streak:
                longest_streak = temp_streak
                longest_start = temp_start
                longest_end = day["date"]
        else:
            temp_streak = 0

    for day in reversed(days):
        if day["contributionCount"] > 0:
            current_streak += 1
        elif day["date"] != today and day["date"] < today:
            break

    contrib_range = (
        f"{datetime.strptime(first_contrib_date, '%Y-%m-%d').strftime('%b %Y')} - Present"
        if first_contrib_date
        else "Present"
    )
    with open(os.path.join(output_dir, "streak.svg"), "w", encoding="utf-8") as f:
        f.write(
            render_streak_svg(
                total_contribs=total_contribs,
                contrib_range=contrib_range,
                current_streak=current_streak,
                longest_streak=longest_streak,
                longest_range=format_date_range(longest_start, longest_end),
            )
        )

    # 3. PROCESS LANGUAGES
    langs: Dict[str, dict] = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            if name not in langs:
                langs[name] = {"size": 0, "color": edge["node"]["color"]}
            langs[name]["size"] += edge["size"]

    sorted_langs = sorted(langs.items(), key=lambda x: x[1]["size"], reverse=True)[:5]
    total_size = sum(item["size"] for item in langs.values())

    with open(os.path.join(output_dir, "langs.svg"), "w", encoding="utf-8") as f:
        f.write(render_langs_svg(sorted_langs, total_size))

    # 4. PROCESS 3D ISOMETRIC CONTRIBUTION CITY (activity.exe)
    with open(os.path.join(output_dir, "activity.svg"), "w", encoding="utf-8") as f:
        f.write(render_activity_svg(cal, total_contribs))

    print("Metrics, streak, languages, and activity skyline SVGs generated in", output_dir)


if __name__ == "__main__":
    build_svgs()
