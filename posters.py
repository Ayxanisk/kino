"""Берёт адреса постеров через официальный API TMDB и пишет их в posters.json.
Ключ лежит в секрете репозитория TMDB_API_KEY и на сайт не попадает."""
import datetime as dt, json, os, re, time, urllib.error, urllib.parse, urllib.request

API = os.environ.get("TMDB_API_URL", "https://api.themoviedb.org/3")
KEY = os.environ.get("TMDB_API_KEY", "").strip()
FRESH_DAYS = 30  # условия TMDB не разрешают хранить данные дольше 6 месяцев
FILMS = {  # вкладка «Фильмы»: id Кинопоиска -> (название, год)
    "535341": ("1+1", 2011), "1108577": ("Зелёная книга", 2018), "448": ("Форрест Гамп", 1994),
    "104938": ("В погоне за счастьем", 2006), "539": ("Умница Уилл Хантинг", 1997),
    "324": ("Поймай меня, если сможешь", 2002), "6877": ("Терминал", 2004),
    "848894": ("Вторая жизнь Уве", 2015), "722951": ("Чудо", 2017),
    "387556": ("Хатико: Самый верный друг", 2009), "485311": ("Король говорит!", 2010),
    "723": ("Планета Ка-Пэкс", 2001),
}
YEARS = {"395709": 2012}  # в TMDB указан другой год, чем на Кинопоиске
ALT = {  # запасное название, если по-русски не нашлось
    "535341": "Intouchables", "468571": "Last Vegas", "427122": "Zombieland", "395709": "A Thousand Words",
    "602749": "War Dogs", "419200": "Kick-Ass", "18120": "Twin Sitters", "458": "Monsters, Inc.",
    "505811": "Friends with Benefits", "96452": "The A-Team", "472105": "Central Intelligence",
    "3563": "Interstate 60", "723": "K-PAX", "430": "Shrek", "279102": "WALL·E", "549198": "Ronal the Barbarian",
    "582170": "We're the Millers", "485261": "Tucker and Dale vs. Evil", "818981": "What We Do in the Shadows",
}


def norm(s):
    return re.sub(r"[^0-9a-zа-я]+", "", (s or "").lower().replace("ё", "е"))


def search(q, **extra):
    p = {"query": q, "language": "ru-RU", "include_adult": "false", **extra}
    head = {"Accept": "application/json"}
    if KEY.startswith("ey"):
        head["Authorization"] = "Bearer " + KEY
    else:
        p["api_key"] = KEY
    req = urllib.request.Request(API + "/search/movie?" + urllib.parse.urlencode(p), headers=head)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)["results"]
        except urllib.error.HTTPError as e:
            if e.code == 401:
                raise SystemExit("TMDB не принял ключ. Проверь секрет TMDB_API_KEY.")
            time.sleep(3 * (attempt + 1))
        except OSError:
            time.sleep(3 * (attempt + 1))
    return []


def pick(results, title, year):
    ok = [r for r in results if r.get("poster_path")
          and abs(int((r.get("release_date") or "0")[:4] or 0) - year) <= 1]
    exact = [r for r in ok if norm(title) in (norm(r.get("title")), norm(r.get("original_title")))]
    return (exact or ok or [None])[0]


def main():
    if not KEY:
        print("Секрет TMDB_API_KEY не задан, постеры пропущены")
        return
    want = dict(FILMS)
    for group in json.load(open("lists.json", encoding="utf-8")).values():
        for card in group:
            kid, title, year = card["p"][0][:3]
            year = YEARS.get(kid, year)
            want.setdefault(kid, (title, year))
    try:
        old = json.load(open("posters.json", encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    today = dt.date.today()
    limit = (today - dt.timedelta(days=FRESH_DAYS)).isoformat()
    out, missing = {}, []
    for kid, (title, year) in want.items():
        if old.get(kid, {}).get("d", "") >= limit:
            out[kid] = old[kid]
            continue
        hit = None
        for q in filter(None, (title, ALT.get(kid))):
            hit = pick(search(q, year=year) or search(q), q, year)
            if hit:
                break
        if hit:
            out[kid] = {"p": hit["poster_path"], "i": hit["id"], "d": today.isoformat()}
        else:
            missing.append(title)
        time.sleep(0.05)
    json.dump(out, open("posters.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    print("постеров:", len(out), "не найдены:", missing)


if __name__ == "__main__":
    main()
