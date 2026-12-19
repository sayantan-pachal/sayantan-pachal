import os
import json
import urllib.error
import urllib.request
import warnings
from datetime import datetime, timezone

USERNAME = "sayantan-pachal"
TOKEN_ENV_VARS = ("GH_PAT", "METRICS_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")

# Corrected GraphQL Query (pullRequests and issues moved under user)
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

    req = urllib.request.Request("https://api.github.com/graphql", 
                                 data=json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8"), 
                                 headers={
                                     "Authorization": f"Bearer {token}",
                                     "Accept": "application/vnd.github+json",
                                     "User-Agent": "github-metrics-builder",
                                 }, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            payload = json.loads(response.read().decode())
    except urllib.error.HTTPError as error:
        if error.code == 401:
            raise RuntimeError("GitHub rejected the authentication token (HTTP 401)") from error
        raise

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
        detail for detail, error_type, message in formatted_errors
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

def format_date_range(start_str, end_str):
    if not start_str or not end_str: return "Present"
    start = datetime.strptime(start_str, "%Y-%m-%d")
    end = datetime.strptime(end_str, "%Y-%m-%d")
    if start.year == end.year:
        return f"{start.strftime('%b %d')} - {end.strftime('%b %d, %Y')}"
    return f"{start.strftime('%b %Y')} - {end.strftime('%b %Y')}"

def build_svgs():
    data, total_stars = fetch_data()
    contribs = data["contributionsCollection"]
    repos = data["repositories"]["nodes"]

    # 1. PROCESS STATS
    total_commits = contribs["totalCommitContributions"] + contribs["restrictedContributionsCount"]
    total_prs = data["pullRequests"]["totalCount"]
    total_issues = data["issues"]["totalCount"]
    total_repos = data["repositories"]["totalCount"]

    template_path = os.path.join("assets", "stats.template.svg")
    output_path = os.path.join("assets", "stats.svg")
    
    with open(template_path, "r", encoding="utf-8") as f:
        stats_svg = f.read()
    
    stats_svg = stats_svg.replace("{{STARS}}", f"{total_stars:,}")
    stats_svg = stats_svg.replace("{{COMMITS}}", f"{total_commits:,}")
    stats_svg = stats_svg.replace("{{PRS}}", f"{total_prs:,}")
    stats_svg = stats_svg.replace("{{ISSUES}}", f"{total_issues:,}")
    stats_svg = stats_svg.replace("{{REPOS}}", f"{total_repos:,}")
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(stats_svg)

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

    streak_template_path = os.path.join("assets", "streak.template.svg")
    streak_output_path = os.path.join("assets", "streak.svg")

    with open(streak_template_path, "r", encoding="utf-8") as f:
        streak_svg = f.read()
        
    streak_svg = streak_svg.replace("{{TOTAL_CONTRIB}}", f"{total_contribs:,}")
    streak_svg = streak_svg.replace("{{CONTRIB_RANGE}}", f"{datetime.strptime(first_contrib_date, '%Y-%m-%d').strftime('%b %Y')} - Present")
    streak_svg = streak_svg.replace("{{CURRENT_STREAK}}", str(current_streak))
    streak_svg = streak_svg.replace("{{LONGEST_STREAK}}", str(longest_streak))
    streak_svg = streak_svg.replace("{{LONGEST_RANGE}}", format_date_range(longest_start, longest_end))
    
    with open(streak_output_path, "w", encoding="utf-8") as f:
        f.write(streak_svg)

    # 3. PROCESS LANGUAGES
    langs = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            if name not in langs:
                langs[name] = {"size": 0, "color": edge["node"]["color"]}
            langs[name]["size"] += edge["size"]

    sorted_langs = sorted(langs.items(), key=lambda x: x[1]["size"], reverse=True)[:5]
    total_size = sum(langs[name]["size"] for name in langs)
    
    langs_template_path = os.path.join("assets", "langs.template.svg")
    langs_output_path = os.path.join("assets", "langs.svg")

    with open(langs_template_path, "r", encoding="utf-8") as f:
        lang_svg = f.read()

    current_x = 24.0
    for i, (name, details) in enumerate(sorted_langs):
        pct = (details["size"] / total_size) * 100 if total_size > 0 else 0
        width = (pct / 100) * 492.0
        
        display_name = name if len(name) < 11 else name[:8] + ".."
        display_pct = f"{pct:.1f}%" if pct >= 0.1 else "<0.1%"
        
        lang_svg = lang_svg.replace(f"{{{{L{i+1}_NAME}}}}", display_name.ljust(10))
        lang_svg = lang_svg.replace(f"{{{{L{i+1}_PCT}}}}", display_pct)
        lang_svg = lang_svg.replace(f"{{{{C{i+1}}}}}", details["color"] or "#858585")
        lang_svg = lang_svg.replace(f"{{{{W{i+1}}}}}", f"{width:.1f}")
        lang_svg = lang_svg.replace(f"{{{{X{i+1}}}}}", f"{current_x:.1f}")
        
        current_x += width

    for i in range(len(sorted_langs), 5):
        lang_svg = lang_svg.replace(f"{{{{L{i+1}_NAME}}}}", "-")
        lang_svg = lang_svg.replace(f"{{{{L{i+1}_PCT}}}}", "0%")
        lang_svg = lang_svg.replace(f"{{{{C{i+1}}}}}", "transparent")
        lang_svg = lang_svg.replace(f"{{{{W{i+1}}}}}", "0")
        lang_svg = lang_svg.replace(f"{{{{X{i+1}}}}}", "0")

    with open(langs_output_path, "w", encoding="utf-8") as f:
        f.write(lang_svg)

    print("Metrics successfully generated in assets folder.")

if __name__ == "__main__":
    build_svgs()