"""Gera estatísticas públicas do perfil usando a API oficial do GitHub."""
import datetime as dt
import html
import json
import os
from pathlib import Path
import urllib.request

username = os.environ["PROFILE_USERNAME"]
token = os.environ["GITHUB_TOKEN"]
query = """
query Profile($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, privacy: PUBLIC, ownerAffiliations: [OWNER], isFork: false) {
      totalCount
      nodes { name stargazerCount }
      pageInfo { endCursor hasNextPage }
    }
  }
}
"""
repo_query = """
query Repos($login: String!, $cursor: String!) {
  user(login: $login) {
    repositories(first: 100, after: $cursor, privacy: PUBLIC, ownerAffiliations: [OWNER], isFork: false) {
      nodes { name stargazerCount }
      pageInfo { endCursor hasNextPage }
    }
  }
}
"""
def fetch(q, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": variables}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "AR-Dev-Labs-profile"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=40) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError("A API não retornou todos os dados: " + str(result["errors"]))
    return result["data"]["user"]

user = fetch(query, {"login": username})
collection = user["contributionsCollection"]
calendar = collection["contributionCalendar"]
repos = user["repositories"]
nodes = list(repos["nodes"])
while repos["pageInfo"]["hasNextPage"]:
    repos = fetch(repo_query, {"login": username, "cursor": repos["pageInfo"]["endCursor"]})["repositories"]
    nodes.extend(repos["nodes"])

# O repositório do perfil é excluído da contagem de projetos.
projects = sum(r["name"].lower() != username.lower() for r in nodes)
stars = sum(r["stargazerCount"] for r in nodes)
days = sorted((d for w in calendar["weeks"] for d in w["contributionDays"]), key=lambda d: d["date"])
recent = days[-30:]
counts = [d["contributionCount"] for d in recent]
# O dia atual pode permanecer zerado até a primeira contribuição.
completed = days[:-1] if days and days[-1]["contributionCount"] == 0 else days
streak = 0
for day in reversed(completed):
    if day["contributionCount"] == 0:
        break
    streak += 1
max_count = max([1] + counts)
width, height = 640, 310
parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
         '<title>Estatísticas reais e atividade recente do GitHub</title>',
         '<defs><linearGradient id="bar" x1="0" y1="1" x2="0" y2="0"><stop stop-color="#007bff"/><stop offset="1" stop-color="#00d9ff"/></linearGradient></defs>',
         '<rect width="640" height="310" rx="12" fill="#08111e"/>',
         '<rect x=".5" y=".5" width="639" height="309" rx="12" fill="none" stroke="#25364d"/>',
         '<g font-family="system-ui,Arial,sans-serif">',
         '<text x="24" y="36" font-size="19" font-weight="600" fill="#e8f2fc">Atividade no GitHub</text>',
         '<text x="616" y="35" font-size="12" text-anchor="end" fill="#92a7bf">Contribuições e commits · 12 meses</text>']
cards = [
    ("Contribuições", calendar["totalContributions"]),
    ("Commits", collection["totalCommitContributions"]),
    ("Projetos", projects),
    ("Estrelas", stars),
]
for i, (label, value) in enumerate(cards):
    center = 80 + i * 160
    if i:
        parts.append(f'<path d="M{i*160} 64V130" stroke="#26374b"/>')
    parts.append(f'<text x="{center}" y="91" text-anchor="middle" font-size="32" font-weight="700" fill="#00d9ff">{value}</text>')
    parts.append(f'<text x="{center}" y="116" text-anchor="middle" font-size="15" fill="#b8c5d9">{html.escape(label)}</text>')
parts.extend([
    '<path d="M24 145H616" stroke="#26374b"/>',
    '<text x="24" y="174" font-size="16" font-weight="600" fill="#e8f2fc">Contribuições — 30 dias</text>',
    '<text x="616" y="174" font-size="14" text-anchor="end" fill="#00d9ff">' + str(sum(counts)) + ' no período · sequência ' + str(streak) + 'd</text>',
    '<path d="M24 267H616M24 225H616M24 183H616" stroke="#233349" stroke-dasharray="3 4"/>'
])
if recent:
    offset = 596 / len(recent)
    for i, day in enumerate(recent):
        x = 24 + i * offset
        count = day["contributionCount"]
        h = (count / max_count) * 78
        if count > 0:
            parts.append(f'<rect x="{x:.2f}" y="{267-h:.2f}" width="{max(2,offset-4):.2f}" height="{h:.2f}" rx="2" fill="url(#bar)"><title>{day["date"]}: {count}</title></rect>')
        else:
            parts.append(f'<rect x="{x:.2f}" y="265" width="{max(2,offset-4):.2f}" height="2" rx="1" fill="#26374b"><title>{day["date"]}: 0</title></rect>')
    def date_label(s):
        return dt.date.fromisoformat(s).strftime("%d/%m")
    parts.append(f'<text x="24" y="291" font-size="13" fill="#92a7bf">{date_label(recent[0]["date"])}</text>')
    parts.append(f'<text x="616" y="291" font-size="13" text-anchor="end" fill="#92a7bf">{date_label(recent[-1]["date"])}</text>')
else:
    parts.append('<text x="320" y="230" font-size="16" text-anchor="middle" fill="#92a7bf">Nenhum registro disponível no período</text>')
parts.append('</g></svg>')
out = Path("generated")
out.mkdir(exist_ok=True)
(out / "atividade.svg").write_text("\n".join(parts), encoding="utf-8")
