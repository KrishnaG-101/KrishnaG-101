"""Build an animated profile chart from the public GitHub calendar. Python 3.10+."""
import re
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from random import Random
from urllib.request import Request, urlopen

URL = "https://github.com/users/KrishnaG-101/contributions"


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.counts = {}
        self.tip = None

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "td" and "data-date" in attrs:
            self.cells[attrs["id"]] = (date.fromisoformat(attrs["data-date"]), int(attrs["data-level"]))
        if tag == "tool-tip":
            self.tip = attrs.get("for")

    def handle_data(self, text):
        match = re.match(r"(No|[\d,]+) contributions?\b", text.strip())
        if self.tip and match:
            self.counts[self.tip] = int(match[1].replace(",", "").replace("No", "0"))

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tip = None


def parse(html):
    parser = Calendar()
    parser.feed(html)
    days = sorted((day, parser.counts[key], level) for key, (day, level) in parser.cells.items())
    if not 365 <= len(days) <= 372:
        raise ValueError("Incomplete public calendar")
    for i, (day, count, level) in enumerate(days):
        if day != days[0][0] + timedelta(days=i) or not 0 <= level <= 4 or bool(level) != bool(count):
            raise ValueError(f"Invalid calendar cell on {day}")
    return days


def render(days):
    start, end = days[0][0], days[-1][0]
    sunday = start - timedelta(days=(start.weekday() + 1) % 7)
    weeks = [0] * ((end - sunday).days // 7 + 1)
    run = best = active = 0
    for day, count, level in days:
        weeks[(day - sunday).days // 7] += count
        run = run + 1 if count else 0
        active += bool(count)
        best = max(best, run)

    # The headline can differ from the visible days. Only sum the cells shown.
    total = sum(weeks)
    seed = Random(101)
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 470" role="img" aria-labelledby="title desc">
<title id="title">Krishna Gelra · GitHub activity from {start} to {end}</title>
<desc id="desc">{total} contributions across {active} active days. Longest run of {best} days. Building height scales with the square root of the weekly total above each column of daily squares.</desc>
<defs>
  <linearGradient id="sky" x2="0" y2="1"><stop stop-color="#050b09"/><stop offset=".35" stop-color="#081912"/><stop offset=".61" stop-color="#103628"/><stop offset=".62" stop-color="#07100d"/></linearGradient>
  <linearGradient id="facade" x2="0" y2="1"><stop stop-color="#32d484"/><stop offset="1" stop-color="#105639"/></linearGradient>
  <pattern id="windows" width="5" height="7" patternUnits="userSpaceOnUse"><path fill="#063c28" d="M0 0h3v4H0z"/></pattern>
  <g id="star" fill="#a3ffd3"><path d="M-1-4h2v8h-2zM-4-1h8v2h-8z"/></g>
</defs>
<style>
text{{font-family:'SFMono-Regular',Consolas,'Liberation Mono',monospace;fill:#a8c5b6;font-size:18px}}
.num{{font-size:36px;font-weight:700;fill:#e4fff0}}
@media (prefers-reduced-motion:no-preference){{
 .tower{{animation:illuminate 9s ease-in-out infinite}}
 .meteor{{animation:shoot 10s linear infinite}}
 .lamp{{animation:blink 4s ease-in-out infinite alternate}}
 @keyframes illuminate{{0%,18%,100%{{opacity:1}}40%,82%{{opacity:.64}}}}
 @keyframes shoot{{0%,18%,100%{{opacity:0}}0%{{transform:translate(115px,-48px)}}5%,11%{{opacity:1}}18%{{transform:translate(-105px,44px)}}}}
 @keyframes blink{{from{{opacity:.28}}to{{opacity:1}}}}
}}
</style>
<rect width="1080" height="470" rx="14" fill="url(#sky)"/>
<path d="M30 94H1050" stroke="#214535"/>
<text x="1046" y="57" text-anchor="end">{start:%d %b %Y} – {end:%d %b %Y}</text>"""]
    add = svg.append
    for x, n, label in [(34, total, "contributions"), (295, active, "active days"), (525, best, "days in a row")]:
        add(f'<text class="num" x="{x}" y="46">{n:,}</text><text x="{x}" y="74">{label}</text>')

    # Pixel night sky. All chart geometry below the stars comes from the calendar.
    for i in range(88):
        x, y = seed.randrange(35, 1045), seed.randrange(110, 268)
        if 912 < x < 1005 and y < 208:
            continue
        if i % 10 == 0:
            add(f'<use href="#star" x="{x}" y="{y}" class="lamp" style="animation-delay:-{i/20}s"/>')
        else:
            add(f'<rect x="{x}" y="{y}" width="2" height="2" fill="#73dbac" opacity=".{seed.randint(2,8)}"/>')
    add('<path fill="#bdffdb" d="M955 120h12v6h-10v8h-6v16h6v8h8v6h16v-6h8v10h-8v6h-10v5h-20v-5h-10v-7h-6v-10h-5v-15h5v-10h7v-7h13z"/>')
    add('<g class="meteor" opacity="0"><path stroke="#6dffb5" stroke-width="2" d="M516 164l7-3m3-1 10-4m4-2 5-2m5-2 2-1"/><use href="#star" x="514" y="165"/></g>')
    pitch = 19
    left = (1080 - pitch * len(weeks)) // 2
    peak = max(weeks) or 1
    for i, n in enumerate(weeks):
        if not n:
            continue
        x = left + pitch * i
        h = round(150 * (n / peak) ** 0.5)
        add(f'<g transform="translate({x} 289)"><title>Week of {sunday + timedelta(weeks=i)} · {n}</title>')
        add(f'<g class="tower" style="animation-delay:-{i * 185}ms">')
        add(f'<rect y="-{h}" width="12" height="{h}" fill="url(#facade)"/>')
        add(f'<rect x="1" y="-{h}" width="10" height="{h}" fill="url(#windows)"/>')
        add(f'<path fill="#0b4731" d="M12 0v-{h}l4 -3v{h}z"/><path fill="#8bffc0" d="M0 -{h}l4 -3h12l-4 3z"/>')
        if h >= 60:
            add(f'<path d="M7 -{h+2}v-13" stroke="#59dc9b" stroke-width="2"/><circle class="lamp" cx="7" cy="-{h+15}" r="2.8" fill="#baffba"/>')
        add('</g></g>')
    add('<path stroke="#53eb96" d="M32 289H1048"/>')
    colors = ['#13261f', '#155538', '#1c8c54', '#40d27c', '#79ffb0']
    for day, n, level in days:
        col, row = divmod((day - sunday).days, 7)
        x, y = left + pitch * col, 304 + pitch * row
        if day.day == 1 and col < len(weeks) - 1:
            add(f'<text x="{x}" y="457">{day:%b}</text>')
        add(f'<rect x="{x}" y="{y}" width="16" height="16" rx="2" fill="{colors[level]}"><title>{day} · {n}</title></rect>')
    return "\n".join(svg + ["</svg>", ""])


if __name__ == "__main__":
    with urlopen(Request(URL, headers={"Accept-Language": "en", "User-Agent": "KrishnaG-101-profile"}), timeout=30) as response:
        days = parse(response.read().decode("utf-8"))
    Path(__file__).with_name("skyline.svg").write_text(render(days), encoding="utf-8", newline="\n")
