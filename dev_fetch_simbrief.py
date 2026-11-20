import json

import httpx

cfg = json.load(open("config.json", encoding="utf-8"))
sb = cfg.get("simbrief") or {}
params = {"json": "v2", "client": "simnav"}
if sb.get("userid"):
    params["userid"] = sb["userid"]
elif sb.get("username"):
    params["username"] = sb["username"]

r = httpx.get(
    "https://www.simbrief.com/api/xml.fetcher.php",
    params=params,
    timeout=60,
    follow_redirects=True,
    headers={"User-Agent": "SimNav/0.1 (flight deck)"},
)
print("status", r.status_code, "bytes", len(r.content))
if r.status_code != 200:
    print(r.text[:1000])
    raise SystemExit(1)

data = r.json()
with open("dev_simbrief_response.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)


def walk(obj, prefix="", out=None):
    if out is None:
        out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{prefix}.{k}" if prefix else k
            if isinstance(v, dict):
                out.append(f"{p} <dict>")
                walk(v, p, out)
            elif isinstance(v, list):
                out.append(f"{p} <list:{len(v)}>")
                if v and isinstance(v[0], dict):
                    walk(v[0], p + "[0]", out)
                elif v and len(out) < 500:
                    out.append(f"{p}[0] = {str(v[0])[:80]}")
            else:
                out.append(f"{p} = {str(v)[:80]}")
    return out


lines = walk(data)
with open("dev_simbrief_keys.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("saved dev_simbrief_response.json and dev_simbrief_keys.txt")
print("lines:", len(lines))
print("\n".join(lines[:200]))
