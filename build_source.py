import json, os, re, urllib.request

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent":"lc-source-builder","Accept":"application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token: req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def clean_version(tag):
    v = tag.lstrip("vV").split("+")[0].split("-")[0]
    return v if re.match(r"^\d+(\.\d+)*$", v) else "1.0"

apps = []
for cfg in json.load(open("apps-config.json", encoding="utf-8")):
    releases = get(f"https://api.github.com/repos/{cfg['repo']}/releases?per_page=10")
    found = None
    releases.sort(key=lambda r: r.get("prerelease", False))
    for rel in releases:
        if rel.get("draft"): continue
        for a in rel["assets"]:
            if a["name"].endswith(cfg["assetPattern"]) and cfg.get("assetExclude","\0") not in a["name"]:
                found = (rel, a); break
        if found: break
    if not found:
        print("skip (no IPA):", cfg["repo"]); continue
    rel, asset = found
    version = clean_version(rel["tag_name"])
    apps.append({
        "name": cfg["name"],
        "bundleIdentifier": cfg["bundleIdentifier"],
        "developerName": cfg["developerName"],
        "subtitle": cfg["subtitle"],
        "localizedDescription": cfg["localizedDescription"],
        "iconURL": cfg["iconURL"],
        "tintColor": cfg["tintColor"],
        "versions": [{
            "version": version,
            "buildVersion": rel["tag_name"],
            "date": rel["published_at"][:10],
            "localizedDescription": (rel.get("body") or "")[:500],
            "downloadURL": asset["browser_download_url"],
            "size": asset["size"],
            "minOSVersion": "15.0"
        }],
        "appPermissions": {"entitlements": [], "privacy": {}}
    })
    print("ok:", cfg["name"], rel["tag_name"], asset["name"])

try:
    apps.extend(json.load(open("static-apps.json", encoding="utf-8")))
except FileNotFoundError:
    pass

source = {
    "name": "Mufeng 软件源",
    "identifier": "top.mufenglab.lcsource",
    "subtitle": "GitHub 开源应用，自动更新",
    "description": "所有 IPA 均链接到各项目官方 GitHub Release，由 GitHub Actions 每6小时自动检查更新。",
    "iconURL": "https://github.com/mufengzed.png",
    "tintColor": "#3B82F6",
    "apps": apps,
    "news": []
}
json.dump(source, open("source.json","w",encoding="utf-8"), ensure_ascii=False, indent=2)
print("source.json written,", len(apps), "apps")
