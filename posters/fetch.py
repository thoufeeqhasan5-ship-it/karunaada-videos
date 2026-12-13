import json, re, time, requests, pathlib
UA = {"User-Agent": "KarunaadaKaigannadiBot/1.1 (https://github.com/thoufeeqhasan5-ship-it/karunaada-videos; posters)"}
OK = re.compile(r"^(CC0|Public domain|PD|CC BY(-SA)? [0-9.]+)", re.I)
TOPICS = {
 "1-obavva": ["Onake Obavva kindi", "Chitradurga Fort"],
 "2-bahubali": ["Gommateshwara Shravanabelagola", "Bahubali statue Shravanabelagola"],
 "3-badami": ["Badami cave temples", "Badami cave temple"],
 "4-hampi": ["Stone chariot Hampi", "Vittala temple chariot Hampi"],
 "5-mysore": ["Mysore Palace illuminated", "Mysore Palace night"],
}
out = pathlib.Path("posters/photos"); out.mkdir(parents=True, exist_ok=True)
def get(url, **kw):
    for i in range(6):
        time.sleep(1.5)
        r = requests.get(url, headers=UA, timeout=90, **kw)
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(10 * (i + 1)); continue
        r.raise_for_status(); return r
    r.raise_for_status()
credits = {}
for key, qs in TOPICS.items():
    got = []
    for q in qs:
        r = get("https://commons.wikimedia.org/w/api.php", params={"action": "query", "format": "json",
            "generator": "search", "gsrsearch": f"{q} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 30,
            "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 2000})
        pages = sorted(((r.json().get("query") or {}).get("pages") or {}).values(), key=lambda p: p.get("index", 99))
        for p in pages:
            ii = (p.get("imageinfo") or [{}])[0]; md = ii.get("extmetadata") or {}
            lic = re.sub(r"<[^>]+>", "", (md.get("LicenseShortName") or {}).get("value", "")).strip()
            art = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", (md.get("Artist") or {}).get("value", ""))).strip()[:60]
            if ii.get("mime") != "image/jpeg" or not OK.match(lic) or min(ii.get("width", 0), ii.get("height", 0)) < 1200:
                continue
            if any(g["title"] == p["title"] for g in got): continue
            got.append({"title": p["title"], "url": ii.get("thumburl") or ii["url"], "licence": lic, "artist": art or "Unknown",
                        "page": ii.get("descriptionurl", ""), "w": ii["width"], "h": ii["height"]})
            if len(got) >= 4: break
        if len(got) >= 4: break
    for k, g in enumerate(got):
        f = out / f"{key}-{k}.jpg"; f.write_bytes(get(g["url"]).content); g["file"] = f.name
        print(key, k, g["title"], g["licence"], g["artist"])
    credits[key] = got
pathlib.Path("posters/credits.json").write_text(json.dumps(credits, ensure_ascii=False, indent=1), encoding="utf-8")
