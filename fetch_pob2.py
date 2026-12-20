import json
import re
import urllib.request

REPO_API = "https://api.github.com/repos/PathOfBuildingCommunity/PathOfBuilding-PoE2/contents"
RAW_BASE = "https://raw.githubusercontent.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/dev"

def fetch_text(url):
    req = urllib.request.Request(url, headers={"User-Agent": "PoE2-PWA-Fetcher"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def get_latest_tree_json():
    folders = json.loads(fetch_text(f"{REPO_API}/src/TreeData?ref=dev"))
    ver_dirs = sorted(
        [f["name"] for f in folders if f["type"] == "dir" and re.match(r"^\d+_\d+", f["name"])],
        key=lambda s: [int(x) for x in re.findall(r"\d+", s)]
    )
    latest = ver_dirs[-1]
    print(f"Stahuji pasivní strom verze: {latest}")
    return json.loads(fetch_text(f"{RAW_BASE}/src/TreeData/{latest}/tree.json")), latest

def parse_passives(tree_json):
    passives = []
    seen = set()
    for node in tree_json.get("nodes", {}).values():
        name = node.get("name", "").strip()
        stats = node.get("stats", [])
        if not name or not stats or name in seen:
            continue
        if node.get("isKeystone") or node.get("isNotable") or node.get("ascendancyName"):
            seen.add(name)
            ntype = "Keystone" if node.get("isKeystone") else ("Ascendancy" if node.get("ascendancyName") else "Notable")
            passives.append({
                "name": name,
                "type": ntype,
                "ascendancy": node.get("ascendancyName", ""),
                "stats": " | ".join(stats)
            })
    return passives

def parse_gems():
    print("Stahuji Gems.lua...")
    lua = fetch_text(f"{RAW_BASE}/src/Data/Gems.lua")
    gems = []
    blocks = re.split(r'\n\t\["[^"]+"\]\s*=\s*\{', lua)
    for b in blocks[1:]:
        name_m = re.search(r'name\s*=\s*"([^"]+)"', b)
        if not name_m:
            continue
        name = name_m.group(1)
        tags_m = re.search(r'tags\s*=\s*\{([^}]+)\}', b)
        tags = re.findall(r'([a-zA-Z0-9_]+)\s*=\s*true', tags_m.group(1)) if tags_m else []
        req_str = re.search(r'reqStr\s*=\s*(\d+)', b)
        req_dex = re.search(r'reqDex\s*=\s*(\d+)', b)
        req_int = re.search(r'reqInt\s*=\s*(\d+)', b)
        gems.append({
            "name": name,
            "type": "Support Gem" if "support" in [t.lower() for t in tags] else "Skill Gem",
            "tags": ", ".join(tags),
            "reqs": f"STR:{req_str.group(1) if req_str else 0} DEX:{req_dex.group(1) if req_dex else 0} INT:{req_int.group(1) if req_int else 0}"
        })
    return gems

def main():
    tree_json, version = get_latest_tree_json()
    data = {
        "version": version,
        "passives": parse_passives(tree_json),
        "gems": parse_gems()
    }
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    print(f"Hotovo! Uloženo {len(data['passives'])} pasivek a {len(data['gems'])} gemů.")

if __name__ == "__main__":
    main()
