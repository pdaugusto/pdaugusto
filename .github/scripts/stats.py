"""Gera dist/stats.svg com as contribuições (públicas + privadas anônimas)."""
import json, os, urllib.request, datetime as dt

USER = os.environ["GH_USER"]
TOKEN = os.environ["GITHUB_TOKEN"]


def gql(query, **vars):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": vars}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    return json.load(urllib.request.urlopen(req))["data"]


base = gql(
    """query($u:String!){user(login:$u){createdAt
      repositories(ownerAffiliations:OWNER,privacy:PUBLIC,first:100){totalCount nodes{stargazerCount}}
      pullRequests{totalCount}
      contributionsCollection{contributionCalendar{totalContributions}
        totalCommitContributions restrictedContributionsCount}}}""",
    u=USER,
)["user"]

year_total = base["contributionsCollection"]["contributionCalendar"]["totalContributions"]
stars = sum(n["stargazerCount"] for n in base["repositories"]["nodes"])

# total de todos os anos
start = dt.datetime.fromisoformat(base["createdAt"].replace("Z", "+00:00"))
now = dt.datetime.now(dt.timezone.utc)
all_time, cur = 0, start
while cur < now:
    end = min(cur + dt.timedelta(days=365), now)
    c = gql(
        """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){
          contributionsCollection(from:$f,to:$t){contributionCalendar{totalContributions}}}}""",
        u=USER, f=cur.isoformat(), t=end.isoformat(),
    )
    all_time += c["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    cur = end

rows = [
    ("Contribuições no total", all_time),
    ("Contribuições no último ano", year_total),
    ("Pull requests", base["pullRequests"]["totalCount"]),
    ("Repositórios públicos", base["repositories"]["totalCount"]),
    ("Estrelas", stars),
]

W, H = 440, 165
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
       '<style>.t{font:600 16px "Segoe UI",Ubuntu,sans-serif;fill:#FF5A1F}'
       '.l{font:500 13px "Segoe UI",Ubuntu,sans-serif;fill:#c9d1d9}'
       '.v{font:700 13px "Segoe UI",Ubuntu,sans-serif;fill:#fff}'
       '.big{font:800 40px "Segoe UI",Ubuntu,sans-serif;fill:#FF5A1F}'
       '.s{font:500 11px "Segoe UI",Ubuntu,sans-serif;fill:#8b949e}</style>',
       f'<rect width="{W}" height="{H}" rx="6" fill="#0d1117"/>',
       '<text class="t" x="22" y="34">Atividade no GitHub</text>']
for i, (label, val) in enumerate(rows[1:]):
    y = 66 + i * 24
    svg.append(f'<circle cx="27" cy="{y-4}" r="3" fill="#FF5A1F"/>')
    svg.append(f'<text class="l" x="38" y="{y}">{label}</text>')
    svg.append(f'<text class="v" x="250" y="{y}" text-anchor="end">{val}</text>')
svg.append(f'<line x1="285" y1="52" x2="285" y2="140" stroke="#30363d"/>')
svg.append(f'<text class="big" x="362" y="104" text-anchor="middle">{all_time}</text>')
svg.append(f'<text class="s" x="362" y="126" text-anchor="middle">contribuições</text>')
svg.append('</svg>')
os.makedirs("dist", exist_ok=True)
open("dist/stats.svg", "w", encoding="utf-8").write("\n".join(svg))
print(rows)
