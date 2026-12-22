import json, os, re, urllib.request

USER = "sulanithinkumar"

def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": USER}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request("https://api.github.com" + path, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)

def replace(text, name, body):
    start, end = f"<!--{name}:START-->", f"<!--{name}:END-->"
    pattern = re.escape(start) + ".*?" + re.escape(end)
    new, count = re.subn(pattern, lambda _: f"{start}\n{body}\n{end}", text, flags=re.S)
    if count != 1:
        raise SystemExit(f"Missing or repeated markers: {name}")
    return new

def clean(s):
    return (s or "").replace("|", "/").replace("<", "&lt;").replace("\n", " ")

def main():
    repos, page = [], 1
    while True:
        batch = api(f"/users/{USER}/repos?per_page=100&page={page}&sort=pushed")
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    own = [r for r in repos if not r["fork"] and r["name"].lower() != USER.lower()]

    skills = {}
    for r in own:
        for lang, size in api(f"/repos/{USER}/{r['name']}/languages").items():
            skills[lang] = skills.get(lang, 0) + size
    names = sorted(skills, key=skills.get, reverse=True)
    for topic in sorted({t for r in own for t in r.get("topics", [])}):
        if topic.lower() not in (n.lower() for n in names):
            names.append(topic)

    rows = ["| Repository | Description | Language |", "|---|---|---|"]
    for r in own[:5]:
        rows.append(f"| [{r['name']}]({r['html_url']}) | {clean(r['description']) or '-'} | {r['language'] or '-'} |")

    profile = api(f"/users/{USER}")
    stars = sum(r["stargazers_count"] for r in own)
    stats = f"**Public repositories:** {profile['public_repos']} · **Stars:** {stars} · **Followers:** {profile['followers']}"

    with open("README.md", encoding="utf-8") as f:
        text = f.read()
    text = replace(text, "SKILLS", " ".join(f"`{n}`" for n in names) or "-")
    text = replace(text, "REPOS", "\n".join(rows))
    text = replace(text, "STATS", stats)
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(text)

if __name__ == "__main__":
    main()
