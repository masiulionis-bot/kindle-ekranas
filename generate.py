#!/usr/bin/env python3
"""
Kindle užsklandos generatorius.

Nupiešia pilkų atspalvių PNG paveikslėlį su:
  - laiku ant „flip“ lapelių ir data
   - šiandienos vardadieniais (iš nameday.abalin.net)
  - lauko temperatūra ir orais (iš open-meteo.com)

Paleidimas:  python3 generate.py [išvesties_aplankas]
Nustatymai keičiami per aplinkos kintamuosius (žr. CONFIG žemiau).
"""
import calendar
import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- CONFIG
CITY = os.environ.get("CITY", "Ringaudai")
LAT = float(os.environ.get("LAT", "54.885"))
LON = float(os.environ.get("LON", "23.80"))
TZ = ZoneInfo(os.environ.get("TZ_NAME", "Europe/Vilnius"))

# Kindle ekranų dydžiai (plotis x aukštis). Sugeneruojami visi trys,
# Kindle'ui nurodykite tą, kuris atitinka jūsų modelį.
SIZES = {
    "600x800": (600, 800),      # Kindle 7-a karta (paprastasis, 2014)
    "758x1024": (758, 1024),    # Kindle Paperwhite 2 (2013)
    "1072x1448": (1072, 1448),  # Kindle Paperwhite 3 (2015), Voyage
}

FONT_DIR = os.environ.get("FONT_DIR", "/usr/share/fonts/truetype/dejavu")
FONT_REG = os.path.join(FONT_DIR, "DejaVuSans.ttf")
FONT_BOLD = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")
FONT_LIGHT = os.path.join(FONT_DIR, "DejaVuSans-ExtraLight.ttf")
FONT_SERIF_BOLD = os.path.join(FONT_DIR, "DejaVuSerif-Bold.ttf")
FONT_COND_BOLD = os.path.join(FONT_DIR, "DejaVuSansCondensed-Bold.ttf")

MONTHS_NOM = ["Sausis", "Vasaris", "Kovas", "Balandis", "Gegužė", "Birželis",
              "Liepa", "Rugpjūtis", "Rugsėjis", "Spalis", "Lapkritis", "Gruodis"]
MONTHS_GEN = ["sausio", "vasario", "kovo", "balandžio", "gegužės", "birželio",
              "liepos", "rugpjūčio", "rugsėjo", "spalio", "lapkričio", "gruodžio"]
WEEKDAYS = ["Pirmadienis", "Antradienis", "Trečiadienis", "Ketvirtadienis",
            "Penktadienis", "Šeštadienis", "Sekmadienis"]
WD_SHORT = ["Pr", "An", "Tr", "Kt", "Pn", "Š", "S"]

WMO_LT = {
    0: "Giedra", 1: "Mažai debesuota", 2: "Debesuota su pragiedruliais",
    3: "Debesuota", 45: "Rūkas", 48: "Rūkas su šerkšnu",
    51: "Silpna dulksna", 53: "Dulksna", 55: "Stipri dulksna",
    56: "Lijundra", 57: "Stipri lijundra",
    61: "Silpnas lietus", 63: "Lietus", 65: "Smarkus lietus",
    66: "Šąlantis lietus", 67: "Stiprus šąlantis lietus",
    71: "Silpnas sniegas", 73: "Sninga", 75: "Smarkus sniegas",
    77: "Sniego kruopos", 80: "Trumpas lietus", 81: "Lietaus protrūkiai",
    82: "Smarkios liūtys", 85: "Trumpas sniegas", 86: "Smarkus snygis",
    95: "Perkūnija", 96: "Perkūnija su kruša", 99: "Stipri perkūnija su kruša",
}


# ---------------------------------------------------------------- DATA
def http_json(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "kindle-ekranas/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _find_lt(obj):
    """Ieško 'lt' reikšmės bet kokio pavidalo JSON atsakyme."""
    if isinstance(obj, dict):
        if isinstance(obj.get("lt"), str):
            return obj["lt"]
        for v in obj.values():
            found = _find_lt(v)
            if found:
                return found
    elif isinstance(obj, list):
        for v in obj:
            found = _find_lt(v)
            if found:
                return found
    return None


def get_namedays(today):
    q = urllib.parse.urlencode({"day": today.day, "month": today.month, "country": "lt"})
    for url in (f"https://nameday.abalin.net/api/V2/date?{q}",
                f"https://nameday.abalin.net/api/V1/getdate?{q}"):
        try:
            text = _find_lt(http_json(url))
            if text:
                names = [n.strip() for n in text.replace(";", ",").split(",") if n.strip()]
                return names
        except Exception as e:  # noqa: BLE001
            print(f"vardadieniai: {url}: {e}", file=sys.stderr)
    return None


def get_weather():
    q = urllib.parse.urlencode({
        "latitude": LAT, "longitude": LON,
        "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m",
        "daily": "temperature_2m_max,temperature_2m_min,weather_code",
        "wind_speed_unit": "ms",
        "timezone": str(TZ), "forecast_days": 2,
    })
    try:
        return http_json(f"https://api.open-meteo.com/v1/forecast?{q}")
    except Exception as e:  # noqa: BLE001
        print(f"orai: {e}", file=sys.stderr)
        return None


# ---------------------------------------------------------------- HOLIDAYS
def easter(year):
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = (h + l - 7 * m + 114) % 31 + 1
    return dt.date(year, month, day)


def first_sunday(year, month):
    d = dt.date(year, month, 1)
    return d + dt.timedelta(days=(6 - d.weekday()) % 7)


def holidays(year):
    e = easter(year)
    h = {
        dt.date(year, 1, 1): "Naujieji metai",
        dt.date(year, 2, 16): "Valstybės atkūrimo diena",
        dt.date(year, 3, 11): "Nepriklausomybės atkūrimo diena",
        e: "Velykos",
        e + dt.timedelta(days=1): "Antroji Velykų diena",
        dt.date(year, 5, 1): "Darbo diena",
        first_sunday(year, 5): "Motinos diena",
        first_sunday(year, 6): "Tėvo diena",
        dt.date(year, 6, 24): "Joninės",
        dt.date(year, 7, 6): "Valstybės diena",
        dt.date(year, 8, 15): "Žolinė",
        dt.date(year, 11, 1): "Visų šventųjų diena",
        dt.date(year, 11, 2): "Vėlinės",
        dt.date(year, 12, 24): "Kūčios",
        dt.date(year, 12, 25): "Kalėdos",
        dt.date(year, 12, 26): "Antroji Kalėdų diena",
    }
    return h


# ---------------------------------------------------------------- DRAWING
def font(path, size):
    return ImageFont.truetype(path, max(8, int(size)))


def text_w(draw, s, f):
    b = draw.textbbox((0, 0), s, font=f)
    return b[2] - b[0]


def fit_font(draw, s, path, size, max_w):
    f = font(path, size)
    while text_w(draw, s, f) > max_w and size > 10:
        size *= 0.92
        f = font(path, size)
    return f


def wrap(draw, words, f, max_w, sep=", "):
    lines, cur = [], ""
    for i, w in enumerate(words):
        piece = w + (sep.rstrip() if i < len(words) - 1 else "")
        trial = (cur + " " + piece).strip() if cur else piece
        if text_w(draw, trial, f) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = piece
    if cur:
        lines.append(cur)
    return lines


def render(W, H, now, names, weather):
    """Senovinio „flip“ laikrodžio dizainas: laikrodis, apačioje orai, pačioje apačioje vardadieniai."""
    S = 2  # piešiama dvigubu dydžiu ir sumažinama – lygesni kraštai
    W2, H2 = W * S, H * S
    img = Image.new("L", (W2, H2), 255)
    d = ImageDraw.Draw(img)
    u = W2 / 100.0
    M = 6 * u
    today = now.date()
    hol = holidays(today.year)
    lw = max(2, int(0.5 * u))

    # --- Viršuje: data
    y = M * 0.8
    f_wd = font(FONT_BOLD, 5 * u)
    d.text((W2 / 2, y), WEEKDAYS[today.weekday()].upper(), font=f_wd, fill=0, anchor="mt")
    y += 6.6 * u
    date_s = f"{today.year} m. {MONTHS_GEN[today.month - 1]} {today.day} d."
    hol_name = hol.get(today)
    if hol_name:
        date_s += f" · {hol_name}"
    f_dt = fit_font(d, date_s, FONT_REG, 4.2 * u, W2 - 2 * M)
    d.text((W2 / 2, y), date_s, font=f_dt, fill=40, anchor="mt")
    y += 8 * u

    # --- „Flip“ lapeliai (be laikrodžio korpuso)
    y += 2 * u
    gap = 5 * u
    cw = (W2 - 2 * M - gap) / 2
    ch = cw * 1.05
    f_dig = fit_font(d, "88", FONT_COND_BOLD, ch * 0.78, cw * 0.84)
    stack = 4  # matomi apatiniai lapeliai
    for k, txt in enumerate((f"{now:%H}", f"{now:%M}")):
        x0 = M + k * (cw + gap)
        x1 = x0 + cw
        y0, y1 = y, y + ch
        mid = (y0 + y1) / 2
        rad = 2.2 * u
        # lapelių šūsnis apačioje (atrodo, lyg lapeliai sukrauti vienas ant kito)
        for i in range(stack, 0, -1):
            off = i * 0.9 * u
            d.rounded_rectangle([x0 + off * 0.6, mid, x1 - off * 0.6, y1 + off],
                                radius=rad, fill=70 + i * 25)
        # viršutinė pusė (šiek tiek šviesesnė)
        d.rounded_rectangle([x0, y0, x1, mid], radius=rad, fill=48)
        # apatinė pusė (tamsesnė)
        d.rounded_rectangle([x0, mid, x1, y1], radius=rad, fill=22)
        # skaičius: piešiamas ant atskiro sluoksnio, kad abi pusės sutaptų
        d.text(((x0 + x1) / 2, mid), txt, font=f_dig, fill=250, anchor="mm")
        # perskyra tarp lapelių su šešėliu
        d.rectangle([x0, mid - 0.45 * u, x1, mid + 0.45 * u], fill=255)
        d.line([(x0, mid + 0.9 * u), (x1, mid + 0.9 * u)], fill=0, width=max(1, int(0.35 * u)))
        # ašelės šonuose
        for ex in (x0 - 1.2 * u, x1 + 0.2 * u):
            d.rounded_rectangle([ex, mid - 2.6 * u, ex + 1 * u, mid + 2.6 * u],
                                radius=0.4 * u, fill=60)
    y = y + ch + stack * 0.9 * u + 7 * u

    def rule(yy):
        d.line([(M, yy), (W2 - M, yy)], fill=0, width=lw)

    # --- Orai
    f_lab = font(FONT_BOLD, 3.6 * u)
    d.text((W2 / 2, y), f"LAUKE · {CITY.upper()}", font=f_lab, fill=70, anchor="mt")
    y += 6 * u
    if weather and "current" in weather:
        cur = weather["current"]
        t = round(cur["temperature_2m"])
        temp_s = f"{t:+d}°" if t != 0 else "0°"
        f_t = font(FONT_BOLD, 19 * u)
        tb = d.textbbox((0, 0), temp_s, font=f_t)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        desc = WMO_LT.get(cur.get("weather_code"), "")
        lines = [desc, f"Jaučiasi {round(cur['apparent_temperature']):+d}°, vėjas {cur['wind_speed_10m']:.0f} m/s"]
        daily = weather.get("daily", {})
        try:
            lines.append(f"Šiandien {round(daily['temperature_2m_min'][0]):+d}° … "
                         f"{round(daily['temperature_2m_max'][0]):+d}°")
        except (KeyError, IndexError, TypeError):
            pass
        col_w = 46 * u
        total = tw + 5 * u + col_w
        x0 = (W2 - total) / 2
        d.text((x0 - tb[0], y - tb[1]), temp_s, font=f_t, fill=0)
        tx = x0 + tw + 5 * u
        ly = y + max(0, (th - 16 * u) / 2)
        for i, ln in enumerate(lines):
            ff = fit_font(d, ln, FONT_BOLD if i == 0 else FONT_REG, (4.8 if i == 0 else 3.8) * u, col_w)
            d.text((tx, ly), ln, font=ff, fill=0 if i == 0 else 40)
            ly += (6.2 if i == 0 else 5) * u
        y += max(th, ly - y) + 5 * u
    else:
        d.text((W2 / 2, y), "Orų duomenų gauti nepavyko", font=font(FONT_REG, 4.2 * u), fill=60, anchor="mt")
        y += 9 * u

    # --- Vardadieniai (pačioje apačioje)
    rule(y)
    y += 4 * u
    d.text((W2 / 2, y), "VARDADIENIAI", font=f_lab, fill=70, anchor="mt")
    y += 6.5 * u
    room = H2 - M * 0.7 - y
    if names:
        size = 6 * u
        while True:
            fn = font(FONT_BOLD, size)
            lines = wrap(d, names, fn, W2 - 2 * M)
            if len(lines) * fn.size * 1.25 <= room or size < 3 * u:
                break
            size *= 0.92
        for ln in lines:
            d.text((W2 / 2, y), ln, font=fn, fill=0, anchor="mt")
            y += fn.size * 1.25
    else:
        d.text((W2 / 2, y), "Vardadienių gauti nepavyko", font=font(FONT_REG, 4.2 * u), fill=60, anchor="mt")

    # mažas atnaujinimo laikas kampe
    f_up = font(FONT_REG, 2.6 * u)
    d.text((W2 - M * 0.5, M * 0.35), f"atnaujinta {now:%H:%M}", font=f_up, fill=130, anchor="rt")
    return img.resize((W, H), Image.LANCZOS)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "out"
    os.makedirs(out, exist_ok=True)
    now = dt.datetime.now(TZ)
    if os.environ.get("FAKE_NOW"):
        now = dt.datetime.fromisoformat(os.environ["FAKE_NOW"]).replace(tzinfo=TZ)
    if os.environ.get("OFFLINE_TEST"):
        names = ["Liucija", "Kastytis", "Otilija", "Eidvilė"]
        weather = {"current": {"temperature_2m": -2.4, "apparent_temperature": -6.8,
                               "weather_code": 71, "wind_speed_10m": 4.2},
                   "daily": {"temperature_2m_min": [-5.1, -7.0],
                             "temperature_2m_max": [-1.2, -3.3], "weather_code": [71, 3]}}
    else:
        names = get_namedays(now.date())
        weather = get_weather()
    for label, (w, h) in SIZES.items():
        img = render(w, h, now, names, weather)
        path = os.path.join(out, f"kindle_{label}.png")
        img.save(path)  # 8 bitų pilkų atspalvių PNG – toks tinka Kindle užsklandai
        print("išsaugota", path)
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as fh:
        fh.write("<!DOCTYPE html><meta charset=utf-8><title>Kindle ekranas</title>"
                 "<body style='font-family:sans-serif'>"
                 f"<p>Atnaujinta {now:%Y-%m-%d %H:%M}</p>"
                 + "".join(f"<p><a href='kindle_{k}.png'>kindle_{k}.png</a></p>" for k in SIZES)
                 + "<img src='kindle_758x1024.png' style='border:1px solid #999;max-width:100%'>")


if __name__ == "__main__":
    main()
