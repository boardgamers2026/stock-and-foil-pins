"""Build pins.csv and pins-test.csv for Pinterest "Bulk create Pins", then check everything.

Run: python3 scripts/build_csv.py

- Reads data/listings.csv and data/copy.csv, and the PNGs in pins/.
- Schedules 3 pins per listing between START and END, at most 3 a day,
  07:00 to 21:00 UK time, never two pins for one listing within 7 days.
- pins-test.csv gets 3 of the pins (one in December, one mid-January, one on
  the last day) to test the upload. pins.csv gets the rest. The two files never
  share a pin, so uploading both posts each pin once.
- Exits with an error if any check fails.
"""
import csv
import datetime as dt
import pathlib
import random
import re
import sys
from zoneinfo import ZoneInfo

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPO = "boardgamers2026/stock-and-foil-pins"
RAW = f"https://raw.githubusercontent.com/{REPO}/main/pins/"
UK = ZoneInfo("Europe/London")
START = dt.date(2026, 12, 22)
END = dt.date(2027, 1, 31)
DAYS = (END - START).days + 1
PER_DAY = 3
MIN_GAP = dt.timedelta(days=7)
TEMPLATES = ("hero", "hook", "benefit")
COLUMNS = ["Title", "Media URL", "Pinterest board", "Thumbnail", "Description", "Link", "Publish date", "Keywords"]
BOARDS = {"History Posters", "History Map Prints", "Printable History Wall Art", "History Gifts",
          "UK Budget Planner", "UK Side Hustle Tools"}
SEED = 2026

# ------------------------------------------------------------------ text helpers

TOPICS = {
    "4626889606": "Byzantine Empire", "4626875609": "Roman Empire", "4626891660": "Mongol Empire",
    "4617064868": "Kings and Queens of England", "4620499814": "Byzantine Empire",
    "4614376495": "Fall of Rome", "4614391501": "Viking Age", "4614392258": "Persian Empire",
    "4614396568": "Mongol Empire", "4614382575": "Alexander the Great", "4614403796": "Ottoman Empire",
    "4614405300": "Ancient Egypt", "4614403150": "Napoleon", "4617051601": "Kings and Queens of England",
    "4605174629": "Roman Empire", "4605193710": "Fall of Rome", "4620291867": "Byzantine Empire",
    "4606454523": "Persian Empire", "4606455215": "Alexander the Great", "4606457387": "Napoleon",
    "4606474420": "Mongol Empire", "4614366673": "Ottoman Empire", "4614367453": "Viking Age",
    "4614368299": "Ancient Egypt", "4605187809": "Ancient Rome", "4606458397": "World History",
}

# Spreadsheet listings: title stem, board, keywords, and one plain description per template.
SHEETS = {
    "4604151412": {
        "board": "UK Budget Planner",
        "stem": "UK Budget Spreadsheet with 12 Month Bank Balance Forecast",
        "keywords": "UK budget spreadsheet, budget planner, Google Sheets budget, Excel budget template, cash flow forecast",
        "hero": "A UK budget spreadsheet that shows your bank balance for the next 12 months. It works in Excel and Google Sheets. Paste in your bank statement and it sorts every line. It shows the lowest point in each month, not just the month end, so you see a tight month before it arrives. Made for UK households and UK paydays.",
        "hook": "Month end can look fine while your balance dips below zero before payday. This UK budget spreadsheet for Excel and Google Sheets finds the lowest point in every month and forecasts your bank balance 12 months ahead. Start the new year with a budget that looks forward, not back.",
        "benefit": "See your bank balance 12 months ahead. This UK budget planner for Excel and Google Sheets rolls forward each month, flags the tight months and shows what to put aside for annual and one-off costs. A simple start to your New Year budget.",
    },
    "4604568122": {
        "board": "UK Budget Planner",
        "stem": "UK Budget Spreadsheet Pro, Payday to Payday Budget with Savings Pots",
        "keywords": "UK budget spreadsheet, payday budget, savings pots, Google Sheets budget, Excel budget planner",
        "hero": "A UK budget spreadsheet that runs payday to payday, not 1st to 31st. It works in Excel and Google Sheets. Set savings pots, track bills and see what is left in each pay period. Built for UK pay cycles and UK bills.",
        "hook": "Most budgets run from the 1st to the 31st. Your pay does not. This UK budget spreadsheet Pro for Excel and Google Sheets follows your pay period, so each payday starts a fresh plan with savings pots and bills in place.",
        "benefit": "Make your pay last to payday. Set savings pots, plan bills and see what you can spend in each pay period with this UK budget spreadsheet for Excel and Google Sheets. A New Year budget that fits how you get paid.",
    },
    "4603814765": {
        "board": "UK Side Hustle Tools",
        "stem": "Etsy Seller Profit Tracker and Fee Calculator for UK Sellers",
        "keywords": "Etsy profit tracker, Etsy fee calculator, UK Etsy seller, Google Sheets, Excel spreadsheet",
        "hero": "An Etsy profit tracker and fee calculator for UK sellers, for Excel and Google Sheets. Log each order and the sheet takes off Etsy fees, postage and materials, so you see your real profit per sale and per month. Ready for your Self Assessment figures.",
        "hook": "Your Etsy sales are not your profit. Listing fees, transaction fees, payment processing, postage and materials all come out first. This UK Etsy profit tracker for Excel and Google Sheets shows what you keep from each order.",
        "benefit": "Know what you keep from every sale. This Etsy fee calculator and profit tracker for UK sellers works in Excel and Google Sheets. Log your orders and costs and see profit by month and by product.",
    },
    "4603824668": {
        "board": "UK Side Hustle Tools",
        "stem": "UK Side Hustle Tax Tracker 2026/27 with HMRC Mileage Log",
        "keywords": "side hustle tax, HMRC Self Assessment, UK tax tracker, mileage log, Google Sheets",
        "hero": "A UK side hustle tax tracker for the 2026/27 tax year, for Excel and Google Sheets. Log income and costs, record business miles at the HMRC rate of 45p a mile and see a running estimate to set aside. Built around the £1,000 trading allowance and Self Assessment.",
        "hook": "Earn over £1,000 a year from a side hustle? Above the £1,000 trading allowance you need to register for Self Assessment with HMRC. This UK tax tracker for Excel and Google Sheets keeps your income, costs and mileage in one place.",
        "benefit": "Your side hustle tax, sorted. Log income, expenses and business miles at 45p in one UK tax tracker for Excel and Google Sheets. See what to set aside and have your figures ready for HMRC Self Assessment.",
    },
    "4603817341": {
        "board": "UK Side Hustle Tools",
        "stem": "Side Hustle Starter Bundle, UK Tax Tracker plus Etsy Profit Tracker",
        "keywords": "side hustle tax, Etsy profit tracker, HMRC Self Assessment, UK small business spreadsheet, Google Sheets",
        "hero": "Two UK spreadsheets in one bundle: a side hustle tax tracker with HMRC mileage log and an Etsy profit tracker with fee calculator. Both work in Excel and Google Sheets. Track sales, costs and tax side by side from your first order.",
        "hook": "The online Self Assessment deadline is 31 January. Have your side hustle income and costs ready before it lands. This bundle pairs a UK tax tracker with an Etsy profit tracker, for Excel and Google Sheets.",
        "benefit": "Start your side hustle with clean books. Track Etsy profit and UK tax in two linked spreadsheets for Excel and Google Sheets. Log each sale, cost and business mile and keep your HMRC figures in one place.",
    },
}


def title_case(name):
    small = {"and", "of", "the", "with", "to", "plus", "for", "a"}
    words = name.split()
    return " ".join(w if (i and w.lower() in small) or w[:1].isdigit() or w.isupper() else w[:1].upper() + w[1:]
                     for i, w in enumerate(words))


def history_row(row, copy, template):
    lid, kind, name = row["id"], row["type"], row["name"]
    topic = TOPICS[lid]
    is_map = "map" in name.lower()
    nm = title_case(name)
    if kind == "P":
        board = "History Gifts" if template == "benefit" else ("History Map Prints" if is_map else "History Posters")
        kw_core = f"{topic} map poster" if is_map else f"{topic} poster"
        keywords = f"history poster, {kw_core}, history gift, history wall art"
        if template == "hero":
            title = f"{nm} | History Wall Art Print"
            desc = (f"The {name} from Throne & Ruin. A printed matte history poster that sets out the "
                    f"{topic} story on one page, made for a study, office or classroom wall. "
                    f"Free delivery to the UK, US and EU. A {topic} history poster for anyone who loves the past.")
        elif template == "hook":
            title = f"{topic} History Poster: {copy['hook_headline']}"
            desc = (f"{copy['hook_headline']}. {copy['hook_sub']} Our {topic} history poster tells the story "
                    f"on one page. Printed matte poster from Throne & Ruin, the 60-second history channel. "
                    f"Free delivery to the UK, US and EU. History wall art for a study or office.")
        else:
            title = f"{topic} History Gift | {nm}"
            desc = (f"A history gift that hangs on the wall. This {topic} history poster suits birthdays, "
                    f"retirements and anyone who reads history for fun. Printed matte poster from Throne & Ruin "
                    f"with free delivery to the UK, US and EU. {copy['benefit_sub']}")
    else:  # D
        board = "Printable History Wall Art"
        keywords = f"printable wall art, {topic} printable, history printable, instant download"
        if template == "hero":
            title = f"{nm} | Printable History Wall Art"
            desc = (f"The {name} from Throne & Ruin. Printable history wall art: buy it, download the file and "
                    f"print it at home or at a local print shop. A {topic} printable for a study, classroom or "
                    f"office wall, ready the same day.")
        elif template == "hook":
            title = f"{topic} Printable: {copy['hook_headline']}"
            desc = (f"{copy['hook_headline']}. {copy['hook_sub']} This {topic} printable from Throne & Ruin, "
                    f"the 60-second history channel, tells the story on one page. Instant download. Print it "
                    f"at home and frame it for history wall art.")
        else:
            title = f"{topic} Printable Wall Art | Print It Tonight"
            desc = (f"Print it tonight. Frame it tomorrow. This {topic} printable is an instant download, so "
                    f"you can print it at home or at a print shop and have history wall art up the same week. "
                    f"{copy['benefit_sub'].split('. ')[0]}. A last-minute history gift that needs no delivery.")
    return title, board, desc, keywords


def sheet_row(row, copy, template):
    s = SHEETS[row["id"]]
    lead = {"hero": "", "hook": copy["hook_headline"].rstrip("?") + " | ",
            "benefit": copy["benefit_headline"] + " | "}[template]
    title = s["stem"] if template == "hero" else f"{s['stem'].split(',')[0]} | {lead.rstrip(' |')}"
    return title, s["board"], s[template], s["keywords"]


# ------------------------------------------------------------------ scheduling

def windows(row, k):
    """Allowed day-index window for the k-th pin (0,1,2) of a listing."""
    if row["type"] == "S":
        if row["id"] in ("4604151412", "4604568122"):  # budget: start round New Year
            return [(6, 14), (15, 27), (28, DAYS - 1)][k]
        return [(10, 18), (19, 29), (30, DAYS - 1)][k]  # side hustle: January, build to 31 Jan
    return [(0, 13), (14, 27), (28, DAYS - 1)][k]


SLOTS = [(7, 0, 10, 55), (11, 0, 15, 55), (16, 0, 20, 55)]  # UK local windows


def schedule(listings):
    rng = random.Random(SEED)
    for _attempt in range(500):
        load = [0] * DAYS
        used_slots = [set() for _ in range(DAYS)]
        plan, last_day, ok = {}, {}, True
        for k in range(3):
            ids = list(listings)
            rng.shuffle(ids)
            # Template order rotates so each round mixes hero, hook and benefit pins.
            for lid in ids:
                row = listings[lid]
                t = TEMPLATES[(k + int(lid) % 3) % 3]
                lo, hi = windows(row, k)
                if lid in last_day:
                    lo = max(lo, last_day[lid] + 8)  # 8 calendar days keeps the gap over 7 x 24 h
                days = [d for d in range(lo, hi + 1) if load[d] < PER_DAY]
                if not days:
                    ok = False
                    break
                m = min(load[d] for d in days)
                d = rng.choice([d for d in days if load[d] == m])
                slot = rng.choice([s for s in range(3) if s not in used_slots[d]])
                used_slots[d].add(slot)
                load[d] += 1
                last_day[lid] = d
                h0, m0, h1, m1 = SLOTS[slot]
                minutes = rng.randrange(h0 * 60 + m0, h1 * 60 + m1 + 1, 5)
                local = dt.datetime.combine(START + dt.timedelta(days=d), dt.time(minutes // 60, minutes % 60),
                                            tzinfo=UK)
                plan[(lid, t)] = local.astimezone(dt.timezone.utc)
            if not ok:
                break
        if ok and min(load) >= 2:
            return plan
    sys.exit("Could not find a schedule that meets the rules.")


# ------------------------------------------------------------------ build and check

def main():
    listings = {r["id"]: r for r in csv.DictReader(open(ROOT / "data/listings.csv", newline=""))}
    copy = {r["id"]: r for r in csv.DictReader(open(ROOT / "data/copy.csv", newline=""))}
    plan = schedule(listings)
    rows = []
    for (lid, t), when in plan.items():
        row = listings[lid]
        title, board, desc, kw = (sheet_row if row["type"] == "S" else history_row)(row, copy[lid], t)
        rows.append({
            "Title": title, "Media URL": f"{RAW}{lid}-{t}.png", "Pinterest board": board, "Thumbnail": "",
            "Description": desc, "Link": f"https://www.etsy.com/uk/listing/{lid}",
            "Publish date": when.strftime("%Y-%m-%dT%H:%M:%S"), "Keywords": kw,
            "_id": lid, "_when": when, "_file": ROOT / "pins" / f"{lid}-{t}.png",
        })
    rows.sort(key=lambda r: r["_when"])

    # Test rows: first pin, one near 15 January, and one on the last day.
    mid = dt.datetime(2027, 1, 15, 12, tzinfo=dt.timezone.utc)
    test = [rows[0], min(rows, key=lambda r: abs(r["_when"] - mid)), rows[-1]]
    main_rows = [r for r in rows if r not in test]

    problems = check(rows, listings)
    for name, part in (("pins.csv", main_rows), ("pins-test.csv", test)):
        with open(ROOT / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore", quoting=csv.QUOTE_MINIMAL)
            w.writeheader()
            w.writerows(part)
    print(f"pins.csv: {len(main_rows)} rows. pins-test.csv: {len(test)} rows. Total {len(rows)}.")
    print("First:", rows[0]["Publish date"], " Last:", rows[-1]["Publish date"])
    per_day = {}
    for r in rows:
        per_day[r["_when"].date()] = per_day.get(r["_when"].date(), 0) + 1
    print("Pins a day:", dict(sorted({v: list(per_day.values()).count(v) for v in set(per_day.values())}.items())),
          "(pins: days)")
    if problems:
        print("\nPROBLEMS:")
        for p in problems:
            print(" -", p)
        sys.exit(1)
    print("All checks passed.")


def check(rows, listings):
    out = []
    url_re = re.compile(r"^https://raw\.githubusercontent\.com/[\w.-]+/[\w.-]+/main/pins/\d+-(hero|hook|benefit)\.png$")
    link_re = re.compile(r"^https://www\.etsy\.com/uk/listing/\d+$")
    date_re = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$")
    if len(rows) > 200:
        out.append("more than 200 rows")
    if len(rows) != 3 * len(listings):
        out.append(f"expected {3 * len(listings)} pins, got {len(rows)}")
    for r in rows:
        tag = r["Media URL"].rsplit("/", 1)[-1]
        f = r["_file"]
        if not f.exists():
            out.append(f"{tag}: image missing")
        else:
            if f.stat().st_size >= 2_000_000:
                out.append(f"{tag}: image is 2 MB or more")
            if Image.open(f).size != (1000, 1500):
                out.append(f"{tag}: image is not 1000 x 1500")
        if len(r["Title"]) > 100:
            out.append(f"{tag}: title {len(r['Title'])} chars")
        if len(r["Description"]) > 500:
            out.append(f"{tag}: description {len(r['Description'])} chars")
        for field in ("Title", "Description", "Keywords"):
            if "—" in r[field] or "–" in r[field]:
                out.append(f"{tag}: dash in {field}")
        if not url_re.match(r["Media URL"]):
            out.append(f"{tag}: bad media URL")
        if not link_re.match(r["Link"]):
            out.append(f"{tag}: bad link")
        if not date_re.match(r["Publish date"]):
            out.append(f"{tag}: bad date format")
        if r["Pinterest board"] not in BOARDS:
            out.append(f"{tag}: unknown board")
        n_kw = len([k for k in r["Keywords"].split(",") if k.strip()])
        if not 3 <= n_kw <= 5:
            out.append(f"{tag}: {n_kw} keywords")
        local = r["_when"].astimezone(UK)
        if not (dt.time(7, 0) <= local.time() <= dt.time(21, 0)):
            out.append(f"{tag}: time {local.time()} outside 07:00 to 21:00 UK")
        if not (START <= local.date() <= END):
            out.append(f"{tag}: date outside range")
    by_id = {}
    for r in rows:
        by_id.setdefault(r["_id"], []).append(r["_when"])
    for lid, times in by_id.items():
        times.sort()
        for a, b in zip(times, times[1:]):
            if b - a < MIN_GAP:
                out.append(f"{lid}: two pins {b - a} apart")
    per_day = {}
    for r in rows:
        d = r["_when"].astimezone(UK).date()
        per_day[d] = per_day.get(d, 0) + 1
    for d, n in per_day.items():
        if n > PER_DAY:
            out.append(f"{d}: {n} pins")
    return out


if __name__ == "__main__":
    main()
