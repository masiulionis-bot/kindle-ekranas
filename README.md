# Kindle ekranas: laikas, orai, vardadieniai

Šis projektas kas 15 minučių nupiešia paveikslėlį jūsų Kindle užsklandai. Paveikslėlį piešia nemokama GitHub paslauga, todėl jūsų kompiuteris gali būti išjungtas. Paveikslėlyje matysite:

- laiką ant dviejų „flip“ lapelių, kaip senoviniame krintančių lapelių laikrodyje, o virš jų savaitės dieną ir datą (šventes taip pat),
- lauko temperatūrą ir orus Ringauduose (iš open-meteo.com),
- šiandienos vardadienius pačioje apačioje (iš nameday.abalin.net).

> **Laikas.** Užsklanda yra paveikslėlis, todėl laikrodis joje nebėga. Jis rodo paskutinio atnaujinimo laiką, kuris keičiasi kas 15 minučių.

---

## 1 dalis. Paveikslėlio gamyba (GitHub), apie 10 min.

1. Susikurkite nemokamą paskyrą <https://github.com>.
2. Spauskite **+ → New repository**. Pavadinimas: `kindle-ekranas`. Pasirinkite **Public** ir spauskite **Create repository**.
3. Naujoje saugykloje spauskite **uploading an existing file**. Į naršyklės langą nutempkite **visus** šio aplanko failus ir aplankus, įskaitant aplanką `.github`. Spauskite **Commit changes**.
   - Jei aplankas `.github` nenusitempia, sukurkite jo failą rankiniu būdu: **Add file → Create new file**, pavadinimą įrašykite `.github/workflows/atnaujinti.yml`, o turinį nukopijuokite iš to failo.
4. Spauskite **Settings → Pages**. Ties **Source** pasirinkite **GitHub Actions**.
5. Spauskite **Actions → Atnaujinti Kindle ekraną → Run workflow**. Palaukite apie minutę, kol atsiras žalia varnelė.
6. Atidarykite `https://JŪSŲ-VARDAS.github.io/kindle-ekranas/`. Ten pamatysite paveikslėlį ir nuorodas į failus.

**Miesto keitimas.** Faile `.github/workflows/atnaujinti.yml` pakeiskite eilutes `CITY`, `LAT` ir `LON`. Koordinates rasite Google Maps: dešiniu pelės mygtuku spustelėkite vietą žemėlapyje.

### Kurį paveikslėlį naudoti

| Jūsų Kindle | Failas |
|---|---|
| Kindle 7-a karta (paprastasis, 2014) | `kindle_600x800.png` |
| Kindle Paperwhite 2 (2013) | `kindle_758x1024.png` |
| Kindle Paperwhite 3 (2015) arba Voyage | `kindle_1072x1448.png` |

Modelį sužinosite Kindle meniu **Settings → Device Info**. Pagal pirmuosius serijos numerio simbolius jį galima patikrinti čia: <https://wiki.mobileread.com/wiki/Kindle_Serial_Numbers>.

---

## 2 dalis. Kindle paruošimas (jailbreak)

> ⚠️ **Svarbu.** Jailbreak darote savo rizika. Retais atvejais Kindle galima sugadinti. Atidžiai sekite instrukcijas, o jei kas neaišku, klauskite forume.

1. **Patikrinkite programinės įrangos versiją**: **Settings → Device Info**.
   Jei ten parašyta **5.6.5**, **iš karto įjunkite lėktuvo režimą (Airplane Mode)**. Prisijungęs prie „Wi-Fi“, Kindle pats atsinaujins, ir šis paprastas jailbreak būdas nebeveiks.
2. **Jailbreak.** Sekite naujausias instrukcijas <https://kindlemodding.org>. Ten nurodyta, kuris būdas tinka jūsų versijai. Senesniems įrenginiams tinka ir MobileRead forumo skyrius „Kindle Developer's Corner“.
3. Po jailbreak tokia tvarka įdiekite (instrukcijos tame pačiame puslapyje / forume):
   1. **KUAL** (programų paleidiklis)
   2. **MRPI** (paketų diegiklis)
   3. **Screensavers hack (linkss)**, kad Kindle galėtų rodyti savo užsklandas
4. Įdiekite plėtinį **Online Screensaver**. Jo aplanką nukopijuokite į Kindle aplanką `extensions/`. Plėtinį rasite MobileRead forumo temoje „Online screensaver extension“. Paperwhite 2 savininkams forume yra pataisyta versija, kuri atnaujina vaizdą ir Kindle miegant.
5. Atidarykite `extensions/onlinescreensaver/bin/config.sh`. **Nenaudokite Notepad, nes jis sugadina eilučių pabaigas.** Naudokite Notepad++ arba VS Code. Šiame faile:
   - paveikslėlio adresą nustatykite į `https://JŪSŲ-VARDAS.github.io/kindle-ekranas/kindle_758x1024.png` (įrašykite savo modeliui tinkamą failą);
   - atnaujinimo intervalą nustatykite į 15 minučių.
6. Kindle'e atidarykite **KUAL → Online Screensaver → Update now**, tada **Enable auto-update**.
7. „Wi-Fi“ turi likti įjungtas. Užmigdykite Kindle, ir pamatysite savo ekraną.

### Jei kažkas neveikia

- **Rodo senąjį paveikslėlį.** Įjunkite ir vėl išjunkite **auto-update**. Pakeitus nustatymus, to reikia kiekvieną kartą.
- **Paveikslėlis nesiunčiamas.** Seni Kindle kartais nepasiekia `https://` adresų. Forume aprašyta, kaip plėtinyje siuntimą perjungti į `curl -k`.
- **Vaizdas ištemptas arba nukirptas.** Pasirinkote ne tą failą. Pažiūrėkite į lentelę viršuje.
- **Greitai senka baterija.** Pailginkite intervalą iki 30 ar 60 minučių. Pakeitimą padarykite ir `config.sh`, ir `.github/workflows/atnaujinti.yml` (pvz. `cron: "*/30 * * * *"`).

---

## Failai

- `generate.py`: piešia paveikslėlius (Python + Pillow).
- `.github/workflows/atnaujinti.yml`: kas 15 min. paleidžia `generate.py` ir paskelbia rezultatą GitHub Pages svetainėje.

Išbandyti savo kompiuteryje: `pip install pillow`, tada `python generate.py out`.
