"""Gera uma síntese visual compacta com dados reais da API oficial do GitHub."""
import datetime as dt
import html
import json
import os
from pathlib import Path
import urllib.request

QUERY = """
query Profile($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""

def fetch_profile():
    username = os.environ["PROFILE_USERNAME"]
    token = os.environ["GITHUB_TOKEN"]
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": username}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "AR-Dev-Labs-profile"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=40) as response:
        result = json.load(response)
    if result.get("errors") or not result.get("data", {}).get("user"):
        raise RuntimeError("Não foi possível obter os dados do perfil.")
    c = result["data"]["user"]["contributionsCollection"]
    cal = c["contributionCalendar"]
    return {
        "totalContributions": cal["totalContributions"],
        "totalCommitContributions": c["totalCommitContributions"],
        "days": sorted((d for w in cal["weeks"] for d in w["contributionDays"]), key=lambda d: d["date"]),
    }

def num(n):
    return f"{int(n):,}".replace(",", ".")

def short_date(s):
    return dt.date.fromisoformat(s).strftime("%d/%m")

def render(data):
    days = sorted(data["days"], key=lambda d: d["date"])[-14:]
    counts = [int(d["contributionCount"]) for d in days]
    maximum = max([1] + counts)
    active_days = sum(c > 0 for c in counts)
    total = sum(counts)
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="640" height="348" viewBox="0 0 640 348" role="img" aria-labelledby="t d">',
        '<title id="t">Estatísticas reais do GitHub</title>',
        '<desc id="d">Contribuições e commits nos últimos 12 meses, com gráfico de atividade dos últimos 14 dias.</desc>',
        '''<defs>
          <linearGradient id="bg" x1="0" x2="1" y1="0" y2="1"><stop stop-color="#060d15"/><stop offset=".56" stop-color="#0b1722"/><stop offset="1" stop-color="#07111d"/></linearGradient>
          <linearGradient id="card" x1="0" x2="1" y1="0" y2="1"><stop stop-color="#101f2c"/><stop offset="1" stop-color="#0a1421"/></linearGradient>
          <linearGradient id="edge" x1="0" x2="1"><stop stop-color="#0ba8dc"/><stop offset=".50" stop-color="#25485a"/><stop offset="1" stop-color="#0869b3"/></linearGradient>
          <linearGradient id="bar" x1="0" x2="0" y1="1" y2="0"><stop stop-color="#0878e8"/><stop offset="1" stop-color="#38eeff"/></linearGradient>
          <radialGradient id="halo"><stop stop-color="#08beff" stop-opacity=".13"/><stop offset="1" stop-color="#08beff" stop-opacity="0"/></radialGradient>
          <filter id="glow"><feGaussianBlur stdDeviation="2.1" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
        </defs>''',
        '<rect x=".5" y=".5" width="639" height="347" rx="16" fill="url(#bg)" stroke="url(#edge)" stroke-width="1"/>',
        '<ellipse cx="605" cy="20" rx="180" ry="100" fill="url(#halo)"/>',
        '<g stroke="#137ca2" stroke-opacity=".32" fill="none"><path d="M495 14H546L564 31H610"/><path d="M534 14H574L592 31"/><circle cx="610" cy="31" r="2" fill="#27dcff"/></g>',
        '<g font-family="DejaVu Sans,Arial,sans-serif">',
        '<text x="23" y="35" fill="#b8d6e8" font-size="16" font-weight="600">Últimos 12 meses</text>',
    ]
    cards = [
        (20, "Contribuições", data["totalContributions"],
         '<path d="M-16 3H-10L-5 -6L1 9L7 -1H16" fill="none" stroke="#36e0ff" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>'),
        (326, "Commits", data["totalCommitContributions"],
         '<path d="M-17 0H-6M6 0H17" stroke="#36e0ff" stroke-width="2.4" stroke-linecap="round"/><circle r="5.5" fill="none" stroke="#36e0ff" stroke-width="2.4"/>'),
    ]
    for x,label,value,icon in cards:
        parts += [
            f'<rect x="{x}" y="52" width="294" height="106" rx="12" fill="url(#card)" stroke="#244055"/>',
            f'<rect x="{x+1}" y="64" width="3" height="82" rx="1.5" fill="url(#bar)" opacity=".85"/>',
            f'<text x="{x+17}" y="81" font-size="16" font-weight="600" fill="#b8cddb">{label}</text>',
            f'<text x="{x+17}" y="130" font-size="40" font-weight="700" fill="#e7f7ff">{num(value)}</text>',
            f'<circle cx="{x+251}" cy="110" r="26" fill="#0b293a" stroke="#1a5878" stroke-width="1.1"/>',
            f'<g transform="translate({x+251} 110)">{icon}</g>',
        ]
    parts += [
        '<rect x="20" y="174" width="600" height="155" rx="12" fill="url(#card)" stroke="#244055"/>',
        '<text x="37" y="201" font-size="16" font-weight="700" fill="#e7f7ff">Atividade recente</text>',
        '<text x="603" y="201" font-size="13" font-weight="600" text-anchor="end" fill="#50ddff">' + num(total) + (' contribuição' if total == 1 else ' contribuições') + '</text>',
        '<text x="37" y="220" font-size="12" fill="#95acc0">Últimos 14 dias</text>',
        '<text x="603" y="220" font-size="12" fill="#95acc0" text-anchor="end">' + num(active_days) + (' dia ativo' if active_days == 1 else ' dias ativos') + '</text>',
        '<path d="M37 242H603M37 270H603M37 297H603" stroke="#253c4e" stroke-opacity=".75" stroke-dasharray="3 4"/>',
    ]
    if days:
        step = 566/len(days)
        for i,day in enumerate(days):
            count = int(day["contributionCount"])
            x = 37 + i*step + (step-20)/2
            h = 55*count/maximum if count else 2
            fill = "url(#bar)" if count else "#2a4052"
            parts.append(f'<rect x="{x:.2f}" y="{297-h:.2f}" width="20" height="{h:.2f}" rx="{min(3,h/2):.2f}" fill="{fill}"><title>{html.escape(day["date"])}: {count}</title></rect>')
            if count == maximum and count > 0:
                parts.append(f'<circle cx="{x+10:.2f}" cy="{297-h:.2f}" r="2.5" fill="#b3fbff" filter="url(#glow)"/>')
        parts += [
            f'<text x="37" y="315" font-size="12" fill="#95acc0">{short_date(days[0]["date"])}</text>',
            f'<text x="603" y="315" font-size="12" fill="#95acc0" text-anchor="end">{short_date(days[-1]["date"])}</text>',
        ]
    else:
        parts.append('<text x="320" y="270" text-anchor="middle" font-size="14" fill="#95acc0">Sem registros disponíveis no período</text>')
    parts.append('</g></svg>')
    return "\n".join(parts)

def main():
    data = fetch_profile()
    output = Path("generated")
    output.mkdir(exist_ok=True)
    (output / "atividade.svg").write_text(render(data), encoding="utf-8")

if __name__ == "__main__":
    main()
