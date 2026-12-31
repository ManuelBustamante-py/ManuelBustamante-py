"""Genera dist/stats.svg con datos públicos de GitHub. Solo usa la librería estándar."""
import json
import os
import urllib.request
from collections import Counter
from html import escape

USER = os.environ["GITHUB_REPOSITORY_OWNER"]
QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar { totalContributions weeks { contributionDays { contributionCount } } }
    }
    pullRequests { totalCount }
    repositories(first: 100, privacy: PUBLIC, isFork: false, ownerAffiliations: OWNER) {
      totalCount
      nodes { languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } }
    }
  }
}"""


def fetch():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise SystemExit(payload["errors"])
    return payload["data"]["user"]


def render(user):
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in calendar["weeks"]]
    sizes, colors = Counter(), {}
    for repo in user["repositories"]["nodes"]:
        edges = repo["languages"]["edges"]
        repo_total = sum(edge["size"] for edge in edges) or 1
        for edge in edges:  # cada repo pesa lo mismo, sin importar su tamaño
            sizes[edge["node"]["name"]] += edge["size"] / repo_total
            colors[edge["node"]["name"]] = edge["node"]["color"] or "#7d7be8"
    top = sizes.most_common(6)
    total = sum(size for _, size in top) or 1

    numbers = [
        (calendar["totalContributions"], "contribuciones públicas, 1 año"),
        (user["repositories"]["totalCount"], "repositorios públicos"),
        (user["pullRequests"]["totalCount"], "pull requests"),
    ]
    out = []
    for i, (value, label) in enumerate(numbers):
        y = 62 + i * 62
        out.append(f'<text x="36" y="{y}" class="n">{value}</text><text x="36" y="{y + 20}" class="m">{label}</text>')

    peak = max(weeks + [1])
    step = 250 / max(len(weeks), 1)
    for i, week in enumerate(weeks):
        height = 4 + 118 * week / peak
        out.append(
            f'<rect x="{268 + i * step:.1f}" y="{186 - height:.1f}" width="{step * .62:.1f}" height="{height:.1f}" '
            f'rx="1.4" fill="url(#g)" class="b" style="animation-delay:{i * .018:.2f}s"/>'
        )
    out.append('<text x="268" y="44" class="m">actividad por semana</text>')

    out.append('<text x="566" y="44" class="m">lenguajes, promedio por repo</text>')
    x = 566
    for name, size in top:
        width = 298 * size / total
        out.append(f'<rect x="{x:.1f}" y="60" width="{max(width - 2, 1):.1f}" height="10" rx="2" fill="{colors[name]}"/>')
        x += width
    for i, (name, size) in enumerate(top):
        cx, cy = 572 + (i % 2) * 154, 102 + (i // 2) * 34
        out.append(
            f'<circle cx="{cx}" cy="{cy - 4}" r="5" fill="{colors[name]}"/>'
            f'<text x="{cx + 13}" y="{cy}" class="l">{escape(name)} <tspan class="m">{100 * size / total:.0f}%</tspan></text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 226" width="900" height="226" role="img" aria-label="Estadísticas de GitHub de {USER}">
<defs><linearGradient id="g" gradientUnits="userSpaceOnUse" x1="268" x2="518" y1="0" y2="0"><stop stop-color="#4fd3e0"/><stop offset="1" stop-color="#8b7fe8"/></linearGradient></defs>
<style>text{{font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}}.n{{font-size:32px;font-weight:700;fill:#4fd3e0}}.m{{font-size:13px;fill:#8fa0ba}}.l{{font-size:14px;fill:#e6edf7}}
.b{{transform-box:fill-box;transform-origin:bottom;animation:b .8s cubic-bezier(.2,.8,.2,1) both}}@keyframes b{{from{{transform:scaleY(0)}}}}@media(prefers-reduced-motion:reduce){{.b{{animation:none}}}}</style>
<rect x=".5" y=".5" width="899" height="225" rx="16" fill="#070a1a" stroke="#2a3358"/>
{''.join(out)}
</svg>"""


if __name__ == "__main__":
    os.makedirs("dist", exist_ok=True)
    with open("dist/stats.svg", "w", encoding="utf-8") as file:
        file.write(render(fetch()))
