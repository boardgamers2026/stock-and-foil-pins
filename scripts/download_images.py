"""Download each listing photo from Etsy into source/{listing_id}.jpg.

Run: python3 scripts/download_images.py
Skips files that already exist. Tries il_fullxfull first, then il_794xN.
"""
import csv
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "source"
SRC.mkdir(exist_ok=True)


def urls(key):
    a, rest = key.split("/")
    b, c = rest.split("_")
    base = f"https://i.etsystatic.com/68809041/r/il/{a}/{b}"
    return [f"{base}/il_fullxfull.{b}_{c}.jpg", f"{base}/il_794xN.{b}_{c}.jpg"]


failed = []
for row in csv.DictReader(open(ROOT / "data" / "listings.csv", newline="")):
    out = SRC / f"{row['id']}.jpg"
    if out.exists() and out.stat().st_size > 0:
        continue
    for u in urls(row["image_key"]):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            data = urllib.request.urlopen(req, timeout=30).read()
            if data[:2] == b"\xff\xd8":
                out.write_bytes(data)
                print("ok  ", row["id"], u.split("/")[-1])
                break
        except Exception as e:  # noqa: BLE001
            print("fail", row["id"], u.split("/")[-1], e)
    else:
        failed.append(row["id"])

print("missing:", failed or "none")
