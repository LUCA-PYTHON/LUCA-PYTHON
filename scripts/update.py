"""Builds the README images in assets/ from my public repos."""
import collections
import datetime as dt
import json
import os
import subprocess
import tempfile
import urllib.request
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

USER = "LUCA-PYTHON"
AUTHOR = "luca"
AUTO_COMMIT = "Update stats"
WEEKS = 30
PAUSED_AFTER = 30  # days
OUT = Path(__file__).resolve().parent.parent / "assets"

GREEN, BLUE, TEXT, WHITE = "#78c878", "#6cb0f0", "#c9d1d9", "#e6edf3"
ORANGE, YELLOW, GRAY, DIM = "#f08040", "#ffd43b", "#8b949e", "#57606a"
STEEL, AMBER, BG, PANEL = "#7aa7d9", "#d9a53a", "#0d1117", "#11161d"
HEAT = ["#1f2630", "#5b3420", "#93502a", "#cf6b33", "#f79050"]

INFO = [("Name", [("Luca", WHITE)]), ("Focus", [("Rust", ORANGE), ("Python", YELLOW)]),
        ("Platform", [("Linux", WHITE)]), ("Team", [("NexoryDev", WHITE)])]
PROJECTS = [
    {"file": "ferrisdesk", "repo": "Ferrisdesk", "name": "Ferrisdesk", "lang": "Rust", "color": ORANGE,
     "text": ["A terminal written in Rust with its own file manager. Firebu, a little",
              "flame, sits in the corner and reacts to what you do."]},
    {"file": "c-shell", "repo": "C-Shell", "name": "C Shell", "lang": "C", "color": STEEL,
     "text": ["A custom command-line shell written in C for Linux."]},
]
STACK = [
    ("languages", [("Rust", ORANGE, "#6a402b"), ("Python", YELLOW, "#706229"), ("C", STEEL, "#3b5068")]),
    ("tools", [("Linux", "#fcc624", "#6f5c1f"), ("GCC", "#e0787a", "#643d42"), ("Docker", "#4aa8f0", "#285071")]),
    ("web", [("HTML5", "#f0764f", "#6a3c31"), ("CSS3", "#4f9fdc", "#2a4d69"), ("React", "#61dafb", "#316475"),
             ("Flask", "#d5dbe1", "#5f656b")]),
    ("databases", [("MySQL", "#7fb0d6", "#3d5367")]),
]
BUTTONS = [("discord", "Discord", 108, "#5865f2"), ("nexorydev", "NexoryDev", 128, "#30363d"),
           ("python-docs", "Python docs", 148, "#3776ab")]
LANGS = {".py": "Python", ".rs": "Rust", ".c": "C", ".h": "C", ".js": "JavaScript", ".ts": "TypeScript",
         ".html": "HTML", ".css": "CSS", ".sh": "Shell"}
BARS = {"Python": "#4b8bbe", "Rust": ORANGE, "C": "#7f8ea0", "JavaScript": YELLOW, "TypeScript": "#3178c6",
        "HTML": "#f0764f", "CSS": "#4f9fdc", "Shell": GREEN}


# data

def git(*args):
    env = {**os.environ, "TZ": "Europe/Berlin"}
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True, env=env).stdout


def list_repos():
    repos, page = [], 1
    while True:
        req = urllib.request.Request(f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}")
        if token := os.environ.get("GITHUB_TOKEN"):
            req.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(req, timeout=30) as res:
            batch = json.load(res)
        repos += [r["name"] for r in batch if not r["fork"] and r["size"]]
        if len(batch) < 100:
            return repos
        page += 1


def collect(repos):
    """Returns commits per day, bytes per language and the last commit day per repo."""
    days, langs, last = collections.Counter(), collections.Counter(), {}
    with tempfile.TemporaryDirectory() as tmp:
        for repo in repos:
            path = f"{tmp}/{repo}"
            git("clone", "-q", "--bare", f"https://github.com/{USER}/{repo}", path)
            for line in git("-C", path, "log", "--format=%ad%x09%an%x09%s", "--date=format-local:%Y-%m-%d").splitlines():
                date, author, subject = line.split("\t", 2)
                if AUTHOR in author.lower() and subject != AUTO_COMMIT:
                    day = dt.date.fromisoformat(date)
                    days[day] += 1
                    last[repo] = max(day, last.get(repo, day))
            for line in git("-C", path, "ls-tree", "-r", "-l", "HEAD").splitlines():
                meta, name = line.split("\t", 1)
                size, lang = meta.split()[3], LANGS.get(Path(name).suffix)
                if lang and size != "-":
                    langs[lang] += int(size)
    return days, langs, last


def best_streak(days):
    best = run = 0
    prev = None
    for day in sorted(days):
        run = run + 1 if prev and (day - prev).days == 1 else 1
        best, prev = max(best, run), day
    return best


def percentages(langs):
    """Top three languages, rounded so they add up to 100."""
    top = langs.most_common(3)
    total = sum(size for _, size in top)
    exact = [(lang, size * 100 / total) for lang, size in top]
    result = {lang: int(p) for lang, p in exact}
    for lang, _ in sorted(exact, key=lambda x: x[1] % 1, reverse=True)[:100 - sum(result.values())]:
        result[lang] += 1
    return result


def level(count):
    return sum(count >= n for n in (1, 2, 4, 7))


# drawing

def text(x, y, s, color=WHITE, size=19, bold=False, anchor=""):
    extra = ' font-weight="700"' * bold + (f' text-anchor="{anchor}"' if anchor else "")
    return f'<text x="{x:g}" y="{y:g}" fill="{color}" font-size="{size}"{extra}>{escape(s, quote=False)}</text>\n'


def rect(x, y, w, h, fill, rx=0, stroke=""):
    extra = (f' rx="{rx}"' if rx else "") + (f' stroke="{stroke}"' if stroke else "")
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}"{extra}/>\n'


def prompt(y, cmd):
    return (f'<text x="23" y="{y}" fill="{TEXT}" font-size="19"><tspan fill="{GREEN}" font-weight="700">luca@linux</tspan>'
            f':<tspan fill="{BLUE}" font-weight="700">~</tspan>$ {escape(cmd)}</text>\n')


def window(height, title, offset=0):
    s = rect(.5, .5, 855, height - 1, PANEL, 6)
    s += '<path d="M.5 37V6.5a6 6 0 0 1 6-6h843a6 6 0 0 1 6 6V37z" fill="#1b222c"/>\n'
    for x, color in ((21, "#e5534b"), (41, AMBER), (61, "#57ab5a")):
        s += f'<circle cx="{x}" cy="19" r="6" fill="{color}"/>\n'
    s += text(85, 24, title, "#9aa7b5", 15) + rect(.5, .5, 855, height - 1, "none", 6, "#30363d")
    return f'<g transform="translate(0 -{offset})">\n{s}</g>\n' if offset else s


def save(name, height, title, body, width=856):
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" '
        "font-family=\"ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace\">\n"
        f"<title>{escape(title, quote=False)}</title>\n{body}</svg>\n", encoding="utf-8")


def draw_header():
    logo = ("M23 98h14v88h42v22H23zM93 98h14v88h28V98h14v110H93zM163 98h56v22h-42v66h42v22h-56z"
            "M233 98h56v110h-14v-44h-28v44h-14zM247 120v22h28v-22z")
    s = window(239, "luca@linux: ~") + prompt(75, "fastfetch")
    s += f'<path d="{logo}" transform="translate(4 4)" fill="#a9522a" fill-rule="evenodd"/>\n'
    s += f'<path d="{logo}" fill="{ORANGE}" fill-rule="evenodd"/>\n'
    for i, (key, values) in enumerate(INFO):
        y = 121 + i * 28.4
        bold = ' font-weight="700"' if len(values) > 1 else ""
        spans = " + ".join(f'<tspan fill="{c}"{bold}>{escape(v)}</tspan>' for v, c in values)
        s += text(357, y, key, BLUE, bold=True) + f'<text x="487" y="{y:g}" fill="{WHITE}" font-size="19">{spans}</text>\n'
    save("header", 239, "Luca, Rust + Python, Linux, NexoryDev", s)


def draw_projects(last, today):
    # one window cut into slices, so every project can be its own link
    heights = [101 + 26 * len(p["text"]) for p in PROJECTS]
    total = 97 + sum(h + 12 for h in heights) + 8
    save("projects", 97, "~/projects", window(total, "~/projects") + prompt(75, "projects --current"))
    offset = 97
    for p, h in zip(PROJECTS, heights):
        day = last[p["repo"]]
        age = (today - day).days
        status, color = ("active", GREEN) if age <= PAUSED_AFTER else ("paused", AMBER)
        date = f"{day.day} {day:%b}" + (f" {day.year}" if age > 180 else "")
        s = window(total, "~/projects", offset) + rect(23, 0, 810, h, BG) + rect(23, 0, 4, h, p["color"])
        s += text(45, 37, p["name"], size=22, bold=True) + text(815, 32, f"● {status}", color, 17, anchor="end")
        for i, line in enumerate(p["text"]):
            s += text(45, 71 + 26 * i, line, TEXT, 17)
        s += text(45, h - 21, p["lang"], p["color"], 16) + text(71.5 + 9.63 * len(p["lang"]), h - 21, f"last commit {date}", GRAY, 16)
        s += text(815, h - 21, "open repo →", BLUE, 16, anchor="end")
        height = h + (20 if p is PROJECTS[-1] else 12)
        save(p["file"], height, p["name"], s)
        offset += height


def draw_stack():
    s = window(118 + 38.5 * len(STACK), "~/tech-stack") + prompt(75, "tree tech-stack")
    for i, (group, chips) in enumerate(STACK):
        y, x = 113 + i * 38.5, 225
        end = y if i == len(STACK) - 1 else y + 11
        s += f'<path d="M29.5 {y - 11:g}V{end:g}M29.5 {y:g}H57" stroke="{DIM}" fill="none"/>\n' + text(75, y + 7, group, BLUE)
        for name, color, border in chips:
            w = round(26.5 + 10.2 * len(name))
            s += rect(x + .5, y - 15.5, w - 1, 31, BG, 4, border) + text(x + w / 2, y + 6, name, color, 17, anchor="middle")
            x += w + 10
    save("tech-stack", 118 + 38.5 * len(STACK), ", ".join(c[0] for _, chips in STACK for c in chips), s)


def draw_stats(days, langs, today):
    start = today - dt.timedelta(days=today.weekday() + 7 * (WEEKS - 1))
    recent = {day: n for day, n in days.items() if start <= day <= today}
    s = window(396, "~/github-stats") + prompt(76, "htop --languages")
    for i, (lang, p) in enumerate(percentages(langs).items()):
        y = 119 + i * 33.5
        s += text(23, y, lang) + text(123, y, "[", DIM) + rect(140, y - 15, p * 6.12, 16, BARS[lang])
        s += text(768, y, "]", DIM, anchor="end") + text(833, y, f"{p}%", anchor="end")
    s += prompt(235, f"git log --graph --since={WEEKS}.weeks")
    for i in range((today - start).days + 1):
        s += rect(23 + 17 * (i // 7), 257 + 17 * (i % 7), 13, 13, HEAT[level(recent.get(start + dt.timedelta(days=i), 0))], 2)
    numbers = [(sum(recent.values()), "commits"), (len(recent), "active days"), (best_streak(recent), "days, best streak")]
    for i, (n, label) in enumerate(numbers):
        s += (f'<text x="559" y="{290 + i * 31.5:g}" fill="{GRAY}" font-size="15"><tspan fill="{ORANGE}" font-size="21" '
              f'font-weight="700">{n}</tspan> {label}</text>\n')
    save("github-stats", 396, ", ".join(f"{n} {label}" for n, label in numbers), s)


def main():
    today = dt.datetime.now(ZoneInfo("Europe/Berlin")).date()
    days, langs, last = collect(list_repos())
    draw_header()
    draw_projects(last, today)
    draw_stack()
    draw_stats(days, langs, today)
    for name, label, width, color in BUTTONS:
        save(name, 43, label, rect(0, 0, width, 43, color, 4) + text(width / 2, 27, label, "#fff", 17, anchor="middle"), width)


if __name__ == "__main__":
    main()
