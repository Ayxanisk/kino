"""Собирает новые видео с каналов YouTube в videos.json. Запускается GitHub Actions."""
import datetime as dt, json, re, time, urllib.request, xml.etree.ElementTree as ET

DAYS = 60       # сколько дней видео остаётся в списке
PER_CHANNEL = 12
# id канала: (название, тема). Чтобы добавить канал, допиши строку.
CHANNELS = {
    "UC6JRrn_7Qe1CZBcQDMieadw": ("ExileShow", "Шоу"),
    "UCBqUi9mvN_jex4hlpgDP4Ow": ("Елена Райтман", "Истории и влоги"),
    "UCe3gjJcCcC1Gc60ucWX_43g": ("nowkie", "Шоу"),
    "UCwipTluVS2mjuhPtx2WU7eQ": ("Дима Масленников", "Шоу"),
    "UC8G2LhxAOI7n_lVQDUM6FVg": ("Парадеевич", "Шоу"),
    "UCdBOgt356A6sMpOtugvYoGg": ("Лёша Кореш", "Шоу"),
    "UCp0QOno_8FOaGbn8gQujRHQ": ("Канал Коваля", "Шоу"),
    "UCzK8PeP5ERrHUvHQi1Pdr5A": ("ЯЯНА", "Шоу"),
    "UCyJrhZm9KXrzRub3-wD2zWg": ("TheBrianMaps", "Шоу"),
    "UC7bjKwKv9nwxc3HZh6NoqZg": ("ЧЕРНЕЦ", "Познавательное"),
    "UC8M5YVWQan_3Elm-URehz9w": ("Utopia Show", "Познавательное"),
    "UC2Ru64PHqW4FxoP0xhQRvJg": ("ТОПЛЕС", "Познавательное"),
    "UCUHQKxU-_DWsrwBxlKWgsew": ("ЕГОР ШКРЕД", "Шоу"),
    "UCY6zVRa3Km52bsBmpyQnk6A": ("Vert Dider", "Познавательное"),
    "UCQdPrDypfQeY5euAPbdc11g": ("Физика от Побединского", "Познавательное"),
}
SKIP = {"yjsuIcjl0QA", "hWK0FngsT7A"}
NS = {"a": "http://www.w3.org/2005/Atom", "y": "http://www.youtube.com/xml/schemas/2015"}


def load(cid):
    url = "https://www.youtube.com/feeds/videos.xml?channel_id=" + cid
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return ET.fromstring(r.read())
        except Exception as e:
            print(cid, "попытка", attempt + 1, e)
            time.sleep(5 * (attempt + 1))


def length(vid):
    """Длительность в секундах. Если YouTube не отдал страницу, просто не показываем её."""
    try:
        req = urllib.request.Request("https://www.youtube.com/watch?v=" + vid, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            m = re.search(r'"lengthSeconds":"(\d+)"', r.read().decode("utf-8", "replace"))
            return int(m[1]) if m else 0
    except Exception:
        return 0


def parse(root, name, topic):
    for e in root.findall("a:entry", NS):
        vid = e.findtext("y:videoId", namespaces=NS)
        link = e.find("a:link", NS)
        if vid in SKIP or (link is not None and "/shorts/" in link.get("href", "")):
            continue
        yield {"id": vid, "t": e.findtext("a:title", namespaces=NS), "c": name, "g": topic,
               "d": e.findtext("a:published", namespaces=NS)[:10]}


def main():
    old = json.load(open("videos.json", encoding="utf-8"))
    known = {v["id"]: v for v in old["videos"]}
    today = dt.datetime.now(dt.timezone.utc).date()
    limit = (today - dt.timedelta(days=DAYS)).isoformat()
    out, ok = [], 0
    for cid, (name, topic) in CHANNELS.items():
        root = load(cid)
        if root is None:  # канал не ответил: оставляем то, что было
            fresh = [v for v in old["videos"] if v["c"] == name]
        else:
            ok += 1
            fresh = list(parse(root, name, topic))
            got = {v["id"] for v in fresh}
            fresh += [v for v in old["videos"] if v["c"] == name and v["id"] not in got]
        for v in fresh:
            if "s" in known.get(v["id"], {}):
                v["s"] = known[v["id"]]["s"]
        fresh = sorted((v for v in fresh if v["d"] >= limit), key=lambda v: v["d"], reverse=True)
        out += fresh[:PER_CHANNEL]
    for v in out:
        if not v.get("s"):
            v["s"] = length(v["id"])
            if not v["s"]:
                del v["s"]
    if not ok:
        raise SystemExit("YouTube не ответил ни по одному каналу, список не изменён")
    out.sort(key=lambda v: v["d"], reverse=True)
    json.dump({"updated": today.isoformat(), "videos": out},
              open("videos.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("каналов:", ok, "видео:", len(out))


if __name__ == "__main__":
    main()
