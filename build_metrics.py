"""Fetch live GitHub metrics via GraphQL and generate paired dark/light `.exe` SVGs.

Outputs in assets/:
- stats-dark.svg    & stats-light.svg    (metrics.exe  — GITHUB.METRICS • LIVE)
- streak-dark.svg   & streak-light.svg   (streak.exe   — STREAK.TELEMETRY • ACTIVE)
- langs-dark.svg    & langs-light.svg    (langs.exe    — LANG.DISTRIBUTION • SYNCED)
- activity-dark.svg & activity-light.svg (activity.exe — CONTRIBUTION.CITY // SKYLINE • LIVE)

Preserves existing token precedence, HTTP 401 handling, fatal-vs-partial GraphQL
error reporting, and required-field validation.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import urllib.error
import urllib.request
import warnings
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

import theme

USERNAME = "sayantan-pachal"
USER_TOKEN_ENV_VARS = ("GH_PAT", "METRICS_TOKEN", "GH_TOKEN")
TOKEN_ENV_VARS = ("GH_PAT", "METRICS_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")

LANG_COLORS: Dict[str, str] = {
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Python": "#3572A5",
    "HTML": "#e34c26",
    "CSS": "#663399",
    "Java": "#b07219",
    "C++": "#f34b7d",
    "C": "#555555",
    "C#": "#178600",
    "Go": "#00ADD8",
    "Rust": "#dea584",
    "Shell": "#89e051",
    "Dockerfile": "#384d54",
    "Jupyter Notebook": "#DA5B0B",
    "SCSS": "#c6538c",
    "Vue": "#41b883",
    "PHP": "#4F5D95",
    "Ruby": "#701516",
    "Kotlin": "#A97BFF",
    "Swift": "#F05138",
    "Dart": "#00B4AB",
}


class IntegrationForbiddenError(RuntimeError):
    """Raised when a scoped installation GITHUB_TOKEN lacks cross-repo GraphQL access."""

query = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, isFork: false, ownerAffiliations: OWNER) {
      totalCount
      nodes {
        stargazers { totalCount }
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


def _resolve_tokens() -> Tuple[Optional[str], Optional[str], Optional[str]]:
    """Return (user_token, user_token_var, installation_token)."""
    for env_var in USER_TOKEN_ENV_VARS:
        val = (os.environ.get(env_var) or "").strip()
        if val:
            return val, env_var, (os.environ.get("GITHUB_TOKEN") or "").strip() or None
    inst = (os.environ.get("GITHUB_TOKEN") or "").strip() or None
    return None, None, inst


def fetch_data(force_public: bool = False) -> Tuple[dict, str]:
    """Fetch profile metrics. Returns (normalized_user_dict, mode_label).

    Modes:
    - 'graphql' when a user PAT (GH_PAT/METRICS_TOKEN/GH_TOKEN) succeeds.
    - 'public' when --public is passed, no user PAT is set, or a scoped
      GITHUB_TOKEN hits FORBIDDEN / Resource not accessible by integration.

    Bad/expired credentials (HTTP 401, UNAUTHENTICATED, Bad credentials) always
    raise loudly and never silently fall back.
    """
    user_token, user_var, inst_token = _resolve_tokens()

    if force_public:
        print(
            "Warning: --public flag specified; using live public GitHub data "
            "(private repos and private contributions are excluded until METRICS_TOKEN is added).",
            file=sys.stderr,
        )
        return fetch_public_data(token=inst_token), "public"

    if user_token:
        token_to_use = user_token
        is_installation = False
    elif inst_token:
        token_to_use = inst_token
        is_installation = True
    else:
        print(
            "Warning: No GH_PAT, METRICS_TOKEN, or GH_TOKEN set; falling back to live public "
            "GitHub data (private repos and private contributions are excluded until METRICS_TOKEN is added).",
            file=sys.stderr,
        )
        return fetch_public_data(token=None), "public"

    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token_to_use}",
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
        if error.code == 403 and is_installation:
            print(
                "Warning: Scoped GITHUB_TOKEN received HTTP 403 on GraphQL; falling back to live "
                "public GitHub data (private repos and private contributions are excluded until METRICS_TOKEN is added).",
                file=sys.stderr,
            )
            return fetch_public_data(token=inst_token), "public"
        raise

    try:
        parsed = parse_graphql_payload(payload, is_installation_token=is_installation)
        return parsed, "graphql"
    except IntegrationForbiddenError as exc:
        print(
            f"Warning: {exc} Falling back to live public GitHub data "
            "(private repos and private contributions are excluded until METRICS_TOKEN is added).",
            file=sys.stderr,
        )
        return fetch_public_data(token=inst_token), "public"


def _rest_get_json(url: str, token: Optional[str] = None) -> Tuple[object, dict]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "github-metrics-builder",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        resp_headers = {k.lower(): v for k, v in resp.headers.items()}
        return data, resp_headers


def _parse_contributions_html(html: str) -> Tuple[int, List[dict]]:
    """Parse GitHub's live public contributions calendar HTML into GraphQL-shaped weeks."""
    total_match = re.search(
        r'<h2[^>]*id="js-contribution-activity-description"[^>]*>(.*?)</h2>',
        html,
        re.S | re.I,
    )
    header_total: Optional[int] = None
    if total_match:
        num_m = re.search(r"([\d,]+)\s+contribution", total_match.group(1), re.I)
        if num_m:
            header_total = int(num_m.group(1).replace(",", ""))

    # Map tooltip text by cell id
    tip_map: Dict[str, int] = {}
    for m in re.finditer(
        r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>(.*?)</tool-tip>',
        html,
        re.S | re.I,
    ):
        cell_id = m.group(1)
        tip_text = re.sub(r"<[^>]+>", "", m.group(2)).strip()
        if tip_text.lower().startswith("no contribution"):
            tip_map[cell_id] = 0
        else:
            cnt_m = re.match(r"^([\d,]+)\s+contribution", tip_text, re.I)
            if cnt_m:
                tip_map[cell_id] = int(cnt_m.group(1).replace(",", ""))

    days: List[dict] = []
    for m in re.finditer(r"<td\b([^>]*)>", html, re.S | re.I):
        attrs = m.group(1)
        date_m = re.search(r'\bdata-date="(\d{4}-\d{2}-\d{2})"', attrs)
        if not date_m:
            continue
        dt_str = date_m.group(1)
        id_m = re.search(r'\bid="([^"]+)"', attrs)
        cell_id = id_m.group(1) if id_m else ""
        if cell_id in tip_map:
            count = tip_map[cell_id]
        else:
            lvl_m = re.search(r'\bdata-level="(\d)"', attrs)
            count = int(lvl_m.group(1)) if lvl_m else 0
        days.append({"date": dt_str, "contributionCount": count})

    if not days:
        raise RuntimeError(
            "Unable to parse public contributions calendar HTML from GitHub "
            "(no data-date cells found)."
        )

    days.sort(key=lambda d: d["date"])
    weeks: List[dict] = []
    for i in range(0, len(days), 7):
        weeks.append({"contributionDays": days[i : i + 7]})

    computed_total = sum(d["contributionCount"] for d in days)
    final_total = header_total if header_total is not None else computed_total
    return final_total, weeks


def fetch_public_data(token: Optional[str] = None) -> dict:
    """Fetch live public GitHub data using only Python stdlib urllib."""
    user_info, _ = _rest_get_json(f"https://api.github.com/users/{USERNAME}", token=token)
    if not isinstance(user_info, dict):
        raise RuntimeError("Unexpected response from GitHub public user API.")
    public_repos_count = int(user_info.get("public_repos", 0))

    # Paginated public owner repositories
    repos: List[dict] = []
    page = 1
    while True:
        page_items, _ = _rest_get_json(
            f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner&sort=updated&page={page}",
            token=token,
        )
        if not isinstance(page_items, list) or not page_items:
            break
        for repo in page_items:
            if not isinstance(repo, dict) or repo.get("fork"):
                continue
            repos.append(repo)
        if len(page_items) < 100:
            break
        page += 1

    repo_nodes: List[dict] = []
    lang_rate_limited = False
    for repo in repos:
        stars = int(repo.get("stargazers_count", 0))
        edges: List[dict] = []
        lang_url = repo.get("languages_url")
        if lang_url and not lang_rate_limited:
            try:
                lang_map, _ = _rest_get_json(lang_url, token=token)
                if isinstance(lang_map, dict):
                    for l_name, l_size in lang_map.items():
                        edges.append(
                            {
                                "size": int(l_size),
                                "node": {"name": str(l_name), "color": LANG_COLORS.get(str(l_name), "#64748b")},
                            }
                        )
            except urllib.error.HTTPError as err:
                if err.code in (403, 429):
                    lang_rate_limited = True
                    warnings.warn(
                        "GitHub REST rate limit hit on languages_url; falling back to primary repo language.",
                        RuntimeWarning,
                        stacklevel=2,
                    )
                else:
                    raise
        if not edges and repo.get("language"):
            p_lang = str(repo["language"])
            edges.append(
                {
                    "size": 1000,
                    "node": {"name": p_lang, "color": LANG_COLORS.get(p_lang, "#64748b")},
                }
            )
        repo_nodes.append({"stargazers": {"totalCount": stars}, "languages": {"edges": edges}})

    # PR & Issue totals via Search API (graceful fallback on rate limit)
    total_prs = 0
    total_issues = 0
    for label, q in (("pr", f"author:{USERNAME}+type:pr"), ("issue", f"author:{USERNAME}+type:issue")):
        try:
            search_res, _ = _rest_get_json(
                f"https://api.github.com/search/issues?q={q}&per_page=1",
                token=token,
            )
            if isinstance(search_res, dict):
                cnt = int(search_res.get("total_count", 0))
                if label == "pr":
                    total_prs = cnt
                else:
                    total_issues = cnt
        except urllib.error.HTTPError as err:
            if err.code in (403, 429):
                warnings.warn(
                    f"GitHub Search API rate limit hit for {label} count; defaulting to 0.",
                    RuntimeWarning,
                    stacklevel=2,
                )
            else:
                raise

    # Live public contribution calendar HTML
    contrib_req = urllib.request.Request(
        f"https://github.com/users/{USERNAME}/contributions",
        headers={"User-Agent": "github-metrics-builder"},
        method="GET",
    )
    with urllib.request.urlopen(contrib_req, timeout=30) as resp:
        contrib_html = resp.read().decode("utf-8", errors="replace")
    total_contribs, weeks = _parse_contributions_html(contrib_html)

    print(
        f"Public mode fetched: {public_repos_count} public repos, {total_prs} PRs, "
        f"{total_issues} issues, {total_contribs} contributions in the last year "
        "(note: Total Commits uses public contribution calendar total in public mode)."
    )

    return {
        "repositories": {
            "totalCount": public_repos_count,
            "nodes": repo_nodes,
        },
        "pullRequests": {"totalCount": total_prs},
        "issues": {"totalCount": total_issues},
        "contributionsCollection": {
            "totalCommitContributions": total_contribs,
            "restrictedContributionsCount": 0,
            "contributionCalendar": {
                "totalContributions": total_contribs,
                "weeks": weeks,
            },
        },
    }


def parse_graphql_payload(payload: dict, is_installation_token: bool = False) -> dict:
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

    forbidden_errors = [
        detail
        for detail, error_type, message in formatted_errors
        if error_type == "FORBIDDEN"
        or "resource not accessible by integration" in message.lower()
    ]
    if is_installation_token and forbidden_errors:
        raise IntegrationForbiddenError(
            f"Scoped GITHUB_TOKEN hit GraphQL integration restriction: {'; '.join(forbidden_errors)}."
        )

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
            stargazers = repo.get("stargazers")
            if not isinstance(stargazers, dict) or stargazers.get("totalCount") is None:
                missing.append(f"user.repositories.nodes.{index}.stargazers.totalCount")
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
    return user


def format_date_range(start_str: Optional[str], end_str: Optional[str]) -> str:
    if not start_str or not end_str:
        return "No streak yet"
    start = datetime.strptime(start_str, "%Y-%m-%d")
    end = datetime.strptime(end_str, "%Y-%m-%d")
    if start.year == end.year:
        return f"{start.strftime('%b %d')} - {end.strftime('%b %d, %Y')}"
    return f"{start.strftime('%b %Y')} - {end.strftime('%b %Y')}"


def compute_rank(stars: int, commits: int, prs: int, issues: int, repos: int) -> Tuple[str, str, float]:
    """Compute rank tier & ring fill fraction from live GitHub activity."""
    score = stars * 4.0 + commits * 0.14 + prs * 1.4 + issues * 1.0 + repos * 1.2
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
    mode: str = "dark",
) -> str:
    t = theme.get_theme(mode)
    u = f"stats-{t.mode}"
    width, height = 580, 270
    grade, rank_label, pct = compute_rank(
        total_stars, total_commits, total_prs, total_issues, total_repos
    )
    r = 42
    circ = 2 * math.pi * r
    dash = circ * pct
    track_col = "#1e293b" if t.mode == "dark" else "#e2e8f0"

    rows = [
        ("Stars Earned", f"{total_stars:,}"),
        ("Total Commits", f"{total_commits:,}"),
        ("Pull Requests", f"{total_prs:,}"),
        ("Issues Solved", f"{total_issues:,}"),
        ("Public Repos", f"{total_repos:,}"),
    ]
    rows_svg = []
    y = 114
    for label, val in rows:
        rows_svg.append(
            theme.dotted_leader_row(
                28, 326, y, label, val, font_size=13, mode=t.mode, key_color=t.text_secondary
            )
        )
        y += 29

    cx, cy = 458, 160
    content = f"""{theme.section_header(28, 68, "GITHUB.METRICS", right_x=width - 28, status_label="LIVE", mode=t.mode)}
    <line x1="28" y1="78" x2="{width - 28}" y2="78" stroke="{t.divider}" />
{chr(10).join(rows_svg)}
    <!-- Rank Gauge -->
    <rect x="366" y="96" width="184" height="148" rx="10" fill="{t.inner_card_bg}" stroke="{t.border_outer}" stroke-width="1" />
    <g transform="translate({cx}, {cy})">
      <circle cx="0" cy="0" r="{r + 6}" fill="{t.cyan}" fill-opacity="0.06" />
      <circle cx="0" cy="0" r="{r}" fill="none" stroke="{track_col}" stroke-width="6" />
      <circle cx="0" cy="0" r="{r}" fill="none" stroke="url(#{u}-accent)" stroke-width="6"
              stroke-dasharray="{dash:.1f} {circ:.1f}" stroke-linecap="round"
              transform="rotate(-90)" filter="url(#{u}-softglow)" />
      <text x="0" y="10" text-anchor="middle" class="sans" font-size="28" font-weight="800" fill="{t.text_primary}">{theme.esc(grade)}</text>
    </g>
    <text x="{cx}" y="228" text-anchor="middle" class="mono" font-size="10" letter-spacing="1.2" fill="{t.text_secondary}">RANK // {theme.esc(rank_label)}</text>"""

    return theme.window_frame(
        uid="stats",
        width=width,
        height=height,
        title="metrics.exe",
        content=content,
        aria_label=f"Sayantan Pachal — metrics.exe ({t.mode})",
        mode=t.mode,
    )


def render_streak_svg(
    total_contribs: int,
    contrib_range: str,
    current_streak: int,
    longest_streak: int,
    longest_range: str,
    mode: str = "dark",
) -> str:
    t = theme.get_theme(mode)
    u = f"streak-{t.mode}"
    width, height = 580, 270
    r = 32
    circ = 2 * math.pi * r
    ratio = min(1.0, current_streak / max(1, longest_streak, 7))
    dash = circ * max(0.18 if current_streak > 0 else 0.0, ratio)
    track_col = "#1e293b" if t.mode == "dark" else "#e2e8f0"

    bx1, bx2, bx3 = 26, 208, 390
    bw, by, bh = 164, 98, 142

    content = f"""{theme.section_header(26, 68, "STREAK.TELEMETRY", right_x=width - 26, status_label="ACTIVE", mode=t.mode)}
    <line x1="26" y1="78" x2="{width - 26}" y2="78" stroke="{t.divider}" />

    <!-- Tile 1: Total Contributions -->
    <rect x="{bx1}" y="{by}" width="{bw}" height="{bh}" rx="10" fill="{t.inner_card_bg}" stroke="{t.border_outer}" stroke-width="1" />
    <text x="{bx1 + bw / 2:.1f}" y="{by + 30}" text-anchor="middle" class="mono" font-size="10" letter-spacing="1" fill="{t.text_secondary}">TOTAL CONTRIB</text>
    <text x="{bx1 + bw / 2:.1f}" y="{by + 78}" text-anchor="middle" class="sans" font-size="30" font-weight="700" fill="{t.text_primary}">{total_contribs:,}</text>
    <text x="{bx1 + bw / 2:.1f}" y="{by + 114}" text-anchor="middle" class="mono" font-size="10" fill="{t.text_muted}">{theme.esc(contrib_range)}</text>

    <!-- Tile 2: Current Streak -->
    <rect x="{bx2}" y="{by}" width="{bw}" height="{bh}" rx="10" fill="{t.inner_card_bg}" stroke="{t.cyan}" stroke-opacity="0.42" stroke-width="1.1" />
    <text x="{bx2 + bw / 2:.1f}" y="{by + 26}" text-anchor="middle" class="mono" font-size="10" letter-spacing="1" fill="{t.text_secondary}">CURRENT STREAK</text>
    <g transform="translate({bx2 + bw / 2:.1f}, {by + 82})">
      <circle cx="0" cy="0" r="{r}" fill="none" stroke="{track_col}" stroke-width="5.5" />
      <circle cx="0" cy="0" r="{r}" fill="none" stroke="{t.emerald}" stroke-width="5.5"
              stroke-dasharray="{dash:.1f} {circ:.1f}" stroke-linecap="round"
              transform="rotate(-90)" filter="url(#{u}-softglow)" />
      <text x="0" y="9" text-anchor="middle" class="sans" font-size="25" font-weight="700" fill="{t.text_primary}">{current_streak}</text>
    </g>

    <!-- Tile 3: Longest Streak -->
    <rect x="{bx3}" y="{by}" width="{bw}" height="{bh}" rx="10" fill="{t.inner_card_bg}" stroke="{t.border_outer}" stroke-width="1" />
    <text x="{bx3 + bw / 2:.1f}" y="{by + 30}" text-anchor="middle" class="mono" font-size="10" letter-spacing="1" fill="{t.text_secondary}">LONGEST STREAK</text>
    <text x="{bx3 + bw / 2:.1f}" y="{by + 78}" text-anchor="middle" class="sans" font-size="30" font-weight="700" fill="{t.text_primary}">{longest_streak}</text>
    <text x="{bx3 + bw / 2:.1f}" y="{by + 114}" text-anchor="middle" class="mono" font-size="9.5" fill="{t.text_muted}">{theme.esc(longest_range)}</text>"""

    return theme.window_frame(
        uid="streak",
        width=width,
        height=height,
        title="streak.exe",
        content=content,
        aria_label=f"Sayantan Pachal — streak.exe ({t.mode})",
        mode=t.mode,
    )


def render_langs_svg(sorted_langs: List[Tuple[str, dict]], total_size: int, mode: str = "dark") -> str:
    t = theme.get_theme(mode)
    u = f"langs-{t.mode}"
    width, height = 1180, 168
    bar_x, bar_y, bar_w, bar_h = 28, 92, width - 56, 14
    track_col = "#172233" if t.mode == "dark" else "#e2e8f0"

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
        entry_w = max(145.0, len(name) * 8.0 + 88.0)
        if lx + entry_w > width - 24:
            break
        legend.append(
            f'    <circle cx="{lx + 5:.1f}" cy="133" r="4.5" fill="{theme.esc(color)}" />'
            f'<text x="{lx + 16:.1f}" y="137" class="mono" font-size="12">'
            f'<tspan fill="{t.text_primary}" font-weight="600">{theme.esc(name)} </tspan>'
            f'<tspan fill="{t.text_secondary}">{pct_str}</tspan></text>'
        )
        lx += entry_w

    if not sorted_langs:
        legend.append(
            f'    <text x="{bar_x}" y="137" class="mono" font-size="12" fill="{t.text_muted}">No language data available</text>'
        )

    content = f"""  <defs>
    <clipPath id="{u}-barclip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6" />
    </clipPath>
  </defs>
{theme.section_header(28, 70, "LANG.DISTRIBUTION", right_x=width - 28, status_label="SYNCED", status_color=t.cyan, mode=t.mode)}
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6" fill="{track_col}" />
    <g clip-path="url(#{u}-barclip)">
{chr(10).join(segments)}
    </g>
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6"
          fill="none" stroke="{t.divider}" stroke-width="1" />
{chr(10).join(legend)}"""

    return theme.window_frame(
        uid="langs",
        width=width,
        height=height,
        title="langs.exe",
        content=content,
        aria_label=f"Sayantan Pachal — langs.exe ({t.mode})",
        mode=t.mode,
    )


def _skyline_palette(level: int, mode: str) -> Tuple[str, str, str]:
    """Return (top_face, front_face, right_face) shaded colors for tier 0..4."""
    if mode == "dark":
        ramp = {
            0: ("#152030", "#0f1724", "#0b111b"),
            1: ("#0e7490", "#0e4b5c", "#083344"),
            2: ("#22d3ee", "#0891b2", "#0e7490"),
            3: ("#67e8f9", "#22d3ee", "#0891b2"),
            4: ("#6ee7b7", "#34d399", "#059669"),
        }
    else:
        ramp = {
            0: ("#e2e8f0", "#cbd5e1", "#cbd5e1"),
            1: ("#bae6fd", "#7dd3fc", "#38bdf8"),
            2: ("#38bdf8", "#0ea5e9", "#0284c7"),
            3: ("#0284c7", "#0369a1", "#075985"),
            4: ("#10b981", "#059669", "#047857"),
        }
    return ramp[max(0, min(4, level))]


def render_activity_svg(weeks: List[dict], total_contribs: int, mode: str = "dark") -> str:
    """Render 3D isometric skyscraper contribution city (1180x320)."""
    t = theme.get_theme(mode)
    width, height = 1180, 320

    max_count = 0
    week_totals: List[int] = []
    for week in weeks:
        wt = 0
        for day in week.get("contributionDays", []):
            c = int(day.get("contributionCount", 0))
            max_count = max(max_count, c)
            wt += c
        week_totals.append(wt)

    # Exact verified isometric projection (fits symmetrically in 1180x320)
    ox, oy = 173.0, 176.0
    ux, uy = 17.2, 0.0
    vx, vy = -11.0, 10.5
    px, py = 13.8, 0.0
    qx, qy = -8.8, 8.4
    max_h = 92.0

    tile_stroke = "rgba(30,41,59,0.55)" if t.mode == "dark" else "rgba(148,163,184,0.45)"
    win_color = "#ecfeff" if t.mode == "dark" else "#ffffff"
    shapes: List[str] = []

    # Exact painter's algorithm for vx < 0, ux > 0
    for d in range(7):
        for w in range(len(weeks)):
            days = weeks[w].get("contributionDays", [])
            count = int(days[d].get("contributionCount", 0)) if d < len(days) else 0

            gx = ox + w * ux + d * vx
            gy = oy + w * uy + d * vy
            ax, ay = gx, gy
            bx, by = gx + px, gy + py
            cx, cy = gx + px + qx, gy + py + qy
            dx, dy = gx + qx, gy + qy

            if count <= 0:
                level = 0
                h = 0.0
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
                h = max(5.0, (ratio ** 0.72) * max_h)

            top_c, front_c, right_c = _skyline_palette(level, t.mode)

            if h <= 0.0:
                pts = f"{ax:.1f},{ay:.1f} {bx:.1f},{by:.1f} {cx:.1f},{cy:.1f} {dx:.1f},{dy:.1f}"
                shapes.append(
                    f'<polygon points="{pts}" fill="{top_c}" stroke="{tile_stroke}" stroke-width="0.5" />'
                )
            else:
                t_pts = (
                    f"{ax:.1f},{ay - h:.1f} {bx:.1f},{by - h:.1f} "
                    f"{cx:.1f},{cy - h:.1f} {dx:.1f},{dy - h:.1f}"
                )
                f_pts = (
                    f"{dx:.1f},{dy:.1f} {cx:.1f},{cy:.1f} "
                    f"{cx:.1f},{cy - h:.1f} {dx:.1f},{dy - h:.1f}"
                )
                r_pts = (
                    f"{cx:.1f},{cy:.1f} {bx:.1f},{by:.1f} "
                    f"{bx:.1f},{by - h:.1f} {cx:.1f},{cy - h:.1f}"
                )
                shapes.append(
                    f'<polygon points="{f_pts}" fill="{front_c}" />'
                    f'<polygon points="{r_pts}" fill="{right_c}" />'
                    f'<polygon points="{t_pts}" fill="{top_c}" />'
                )
                # Faint glowing window accent lines on taller towers (h >= 34)
                if h >= 34.0:
                    num_lines = 4 if h >= 72.0 else (3 if h >= 52.0 else 2)
                    for li in range(1, num_lines + 1):
                        wy = dy - h * (li / (num_lines + 1))
                        shapes.append(
                            f'<line x1="{dx + 1.8:.1f}" y1="{wy:.1f}" x2="{cx - 1.8:.1f}" y2="{wy:.1f}" '
                            f'stroke="{win_color}" stroke-opacity="0.32" stroke-width="0.9" stroke-linecap="round" />'
                        )

    # Dynamic month labels derived from actual week dates along y=267
    month_labels: List[Tuple[str, float]] = []
    seen_months = set()
    for w, week in enumerate(weeks):
        days = week.get("contributionDays", [])
        if days:
            first_date = days[0].get("date", "")
            if len(first_date) >= 7:
                ym = first_date[:7]
                if ym not in seen_months:
                    seen_months.add(ym)
                    try:
                        ml = datetime.strptime(first_date, "%Y-%m-%d").strftime("%b")
                        mx = ox + w * ux + 6 * vx + px * 0.5
                        month_labels.append((ml, mx))
                    except ValueError:
                        pass
    if len(month_labels) > 12:
        month_labels = month_labels[-12:]
    months_svg = [
        f'    <text x="{mx:.1f}" y="267" text-anchor="middle" class="mono" font-size="10.5" fill="{t.text_muted}">{theme.esc(ml)}</text>'
        for ml, mx in month_labels
    ]

    # Bottom-left Less [5 swatches] More legend (y=295)
    swatch_colors = [_skyline_palette(i, t.mode)[0] for i in range(5)]
    swatch_svg = []
    sw_x = 64
    for col in swatch_colors:
        swatch_svg.append(
            f'<rect x="{sw_x}" y="286" width="11" height="11" rx="2" fill="{col}" stroke="{t.border_outer}" stroke-width="0.6" />'
        )
        sw_x += 15

    # Bottom-right total + mini weekly sparkline polyline (y=295)
    spark_w, spark_h = 88.0, 14.0
    spark_x, spark_y = width - 116.0, 284.0
    max_wt = max(1, max(week_totals) if week_totals else 1)
    if len(week_totals) > 1:
        spark_pts = [
            f"{spark_x + (i / (len(week_totals) - 1)) * spark_w:.1f},{spark_y + spark_h - (wt / max_wt) * spark_h:.1f}"
            for i, wt in enumerate(week_totals)
        ]
    else:
        spark_pts = [
            f"{spark_x:.1f},{spark_y + spark_h:.1f}",
            f"{spark_x + spark_w:.1f},{spark_y + spark_h:.1f}",
        ]

    content = f"""{theme.section_header(28, 60, "CONTRIBUTION.CITY", sub_text="SKYLINE", mode=t.mode)}
    <text x="{width - 28}" y="60" text-anchor="end" font-family="{theme.FONT_MONO}" font-size="11">{theme.status_pill("LIVE", t.emerald, mode=t.mode)}</text>
    <!-- 3D Isometric Skyscraper Contribution City -->
    <g>
      {chr(10).join(f"      {s}" for s in shapes)}
    </g>
    <!-- Dynamic Month Labels -->
{chr(10).join(months_svg)}
    <!-- Bottom Legend -->
    <text x="28" y="295" class="mono" font-size="10.5" fill="{t.text_muted}">Less</text>
    {"".join(swatch_svg)}
    <text x="145" y="295" class="mono" font-size="10.5" fill="{t.text_muted}">More</text>
    <!-- Annual Total + Mini Weekly Sparkline -->
    <text x="{width - 130}" y="295" text-anchor="end" class="mono" font-size="11" fill="{t.text_secondary}">{total_contribs:,} contributions in the last year</text>
    <polyline points="{' '.join(spark_pts)}" fill="none" stroke="{t.emerald}" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round" opacity="0.9" />"""

    return theme.window_frame(
        uid="activity",
        width=width,
        height=height,
        title="activity.exe",
        content=content,
        aria_label=f"Sayantan Pachal — activity.exe ({t.mode})",
        mode=t.mode,
    )


def build_svgs(
    data: Optional[dict] = None,
    output_dir: str = "assets",
    force_public: bool = False,
) -> str:
    mode_used = "provided"
    if data is None:
        data, mode_used = fetch_data(force_public=force_public)

    contribs = data["contributionsCollection"]
    repos = data["repositories"]["nodes"]

    total_stars = sum(r["stargazers"]["totalCount"] for r in repos)
    total_commits = contribs["totalCommitContributions"] + contribs["restrictedContributionsCount"]
    total_prs = data["pullRequests"]["totalCount"]
    total_issues = data["issues"]["totalCount"]
    total_repos = data["repositories"]["totalCount"]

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
    longest_range = format_date_range(longest_start, longest_end)

    langs: Dict[str, dict] = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            if name not in langs:
                langs[name] = {"size": 0, "color": edge["node"]["color"]}
            langs[name]["size"] += edge["size"]

    sorted_langs = sorted(langs.items(), key=lambda x: x[1]["size"], reverse=True)[:5]
    total_size = sum(item["size"] for item in langs.values())

    os.makedirs(output_dir, exist_ok=True)
    for mode in ("dark", "light"):
        with open(os.path.join(output_dir, f"stats-{mode}.svg"), "w", encoding="utf-8") as f:
            f.write(
                render_metrics_svg(
                    total_stars, total_commits, total_prs, total_issues, total_repos, mode=mode
                )
            )
        with open(os.path.join(output_dir, f"streak-{mode}.svg"), "w", encoding="utf-8") as f:
            f.write(
                render_streak_svg(
                    total_contribs, contrib_range, current_streak, longest_streak, longest_range, mode=mode
                )
            )
        with open(os.path.join(output_dir, f"langs-{mode}.svg"), "w", encoding="utf-8") as f:
            f.write(render_langs_svg(sorted_langs, total_size, mode=mode))
        with open(os.path.join(output_dir, f"activity-{mode}.svg"), "w", encoding="utf-8") as f:
            f.write(render_activity_svg(cal, total_contribs, mode=mode))

    print(f"Generated paired dark/light stats, streak, langs, and activity SVGs in {output_dir} (mode={mode_used}).")
    return mode_used


def main() -> None:
    parser = argparse.ArgumentParser(description="Build GitHub metrics, streak, langs, and activity SVGs.")
    parser.add_argument(
        "--public",
        action="store_true",
        help="Fetch live public GitHub data without requiring a Personal Access Token.",
    )
    args = parser.parse_args()
    build_svgs(force_public=args.public)


if __name__ == "__main__":
    main()
