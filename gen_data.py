#!/usr/bin/env python3
"""Sukuria laikrodis_data.js su šios dienos orais (Ringaudai) ir vardadieniais.
Paleidžiama GitHub Actions aplinkoje; rezultatą deda į nurodytą aplanką (site)."""
import datetime as dt
import json
import os
import sys
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

LAT = float(os.environ.get("LAT", "54.885"))
LON = float(os.environ.get("LON", "23.80"))
TZ = ZoneInfo(os.environ.get("TZ_NAME", "Europe/Vilnius"))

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


def http_json(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "kindle-ekranas/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _find_lt(obj):
    if isinstance(obj, dict):
        if isinstance(obj.get("lt"), str):
            return obj["lt"]
        for v in obj.values():
            f = _find_lt(v)
            if f:
                return f
    elif isinstance(obj, list):
        for v in obj:
            f = _find_lt(v)
            if f:
                return f
    return None


def get_namedays(today):
    q = urllib.parse.urlencode({"day": today.day, "month": today.month, "country": "lt"})
    for url in (f"https://nameday.abalin.net/api/V2/date?{q}",
                f"https://nameday.abalin.net/api/V1/getdate?{q}"):
        try:
            text = _find_lt(http_json(url))
            if text:
                return [n.strip() for n in text.replace(";", ",").split(",") if n.strip()]
        except Exception as e:  # noqa: BLE001
            print(f"vardadieniai: {url}: {e}", file=sys.stderr)
    return []


def get_weather():
    q = urllib.parse.urlencode({
        "latitude": LAT, "longitude": LON,
        "current": "temperature_2m,weather_code",
        "timezone": str(TZ),
    })
    try:
        return http_json(f"https://api.open-meteo.com/v1/forecast?{q}")
    except Exception as e:  # noqa: BLE001
        print(f"orai: {e}", file=sys.stderr)
        return None


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "site"
    os.makedirs(out, exist_ok=True)
    now = dt.datetime.now(TZ)

    orai = ""
    w = get_weather()
    if w and "current" in w:
        t = w["current"].get("temperature_2m")
        code = w["current"].get("weather_code", 0)
        if t is not None:
            temp = f"{t:.0f}°".replace("-", "−")  # dailus minuso ženklas
            desc = WMO_LT.get(code, "")
            orai = f"{temp} · {desc}" if desc else temp

    vardai = ", ".join(get_namedays(now.date()))

    data = {"orai": orai, "vardai": vardai}
    js = "window.KDATA = %s;\n" % json.dumps(data, ensure_ascii=False)
    path = os.path.join(out, "laikrodis_data.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write(js)
    print(js)


if __name__ == "__main__":
    main()
