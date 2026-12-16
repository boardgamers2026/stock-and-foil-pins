"""Render Pinterest pins (1000 x 1500 PNG) for Stock and Foil.

Usage:
  python3 scripts/render.py                 # every listing, all 3 templates -> pins/
  python3 scripts/render.py --samples       # sample set -> samples/
  python3 scripts/render.py --only 4626889606

Wording lives in data/copy.csv. Listing facts live in data/listings.csv.
Templates: hero, hook, benefit.
"""
import argparse
import csv
import pathlib
import re

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = pathlib.Path(__file__).resolve().parent.parent
W, H = 1000, 1500
FONTS = ROOT / "fonts"

F_DISPLAY = FONTS / "cinzel/cinzel-latin-700-normal.woff"
F_DISPLAY_HEAVY = FONTS / "cinzel/cinzel-latin-900-normal.woff"
F_SERIF = FONTS / "eb-garamond/eb-garamond-latin-500-normal.woff"
F_SERIF_IT = FONTS / "eb-garamond/eb-garamond-latin-400-italic.woff"
F_SANS = FONTS / "inter/inter-latin-500-normal.woff"
F_SANS_BOLD = FONTS / "inter/inter-latin-700-normal.woff"
F_SANS_BLACK = FONTS / "inter/inter-latin-800-normal.woff"

# History palette
H_BG = (17, 15, 13)
H_BG2 = (28, 24, 20)
H_GOLD = (212, 175, 95)
H_GOLD_DIM = (150, 122, 66)
H_CREAM = (240, 230, 208)
# Spreadsheet palette
S_BG = (248, 246, 241)
S_INK = (24, 32, 38)
S_MUTED = (92, 102, 110)
S_GREEN = (31, 122, 72)
S_CARD = (255, 255, 255)

MIN_HEADLINE_PX = 70


def font(path, size):
    return ImageFont.truetype(str(path), size)


def wrap(draw, text, fnt, max_w):
    """Wrap text, then narrow the box if the last line holds one lonely word."""
    lines = _wrap(draw, text, fnt, max_w)
    if len(lines) < 2 or " " in lines[-1]:
        return lines
    n = len(lines)
    for k in range(1, 30):
        test = _wrap(draw, text, fnt, max_w * (1 - k * 0.01))
        if len(test) > n:
            break
        if " " in test[-1]:
            return test
    return lines


def _wrap(draw, text, fnt, max_w):
    # Keep numbers with their units on one line: "AD 117", "31 January", "330 BC".
    text = re.sub(r"\b(AD) (\d)", "\\1\u00a0\\2", text)
    text = re.sub(r"(\d) (January|BC|ft|in)\b", "\\1\u00a0\\2", text)
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=fnt) <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return [l.replace("\u00a0", " ") for l in lines]


def fit_text(draw, text, path, max_w, max_lines, start, floor):
    """Largest size from start down to floor where text fits in max_lines."""
    size = start
    while size >= floor:
        f = font(path, size)
        lines = wrap(draw, text, f, max_w)
        if len(lines) <= max_lines and all(draw.textlength(l, font=f) <= max_w for l in lines):
            return f, lines
        size -= 2
    f = font(path, floor)
    return f, wrap(draw, text, f, max_w)


def draw_lines(draw, lines, fnt, y, fill, center=True, x=0, gap=1.12, width=W):
    asc, desc = fnt.getmetrics()
    lh = int((asc + desc) * gap)
    for line in lines:
        tw = draw.textlength(line, font=fnt)
        lx = (width - tw) / 2 if center else x
        draw.text((lx, y), line, font=fnt, fill=fill)
        y += lh
    return y


def block_height(fnt, n, gap=1.12):
    asc, desc = fnt.getmetrics()
    return int((asc + desc) * gap) * n


def spaced(draw, xy_center, text, fnt, fill, tracking=6):
    """Draw small caps label with letter spacing, centred on x."""
    total = sum(draw.textlength(c, font=fnt) for c in text) + tracking * (len(text) - 1)
    x = xy_center[0] - total / 2
    for c in text:
        draw.text((x, xy_center[1]), c, font=fnt, fill=fill)
        x += draw.textlength(c, font=fnt) + tracking


def load_photo(listing_id):
    return Image.open(ROOT / "source" / f"{listing_id}.jpg").convert("RGB")


def photo_to_width(photo, w, max_h=None):
    ph = round(photo.height * w / photo.width)
    if max_h and ph > max_h:
        # Crop top and bottom evenly to fit the box
        return ImageOps.fit(photo, (w, max_h), Image.LANCZOS, centering=(0.5, 0.45))
    return photo.resize((w, ph), Image.LANCZOS)


def paste_framed(img, photo, x, y, border, colour):
    d = ImageDraw.Draw(img)
    d.rectangle([x - border, y - border, x + photo.width + border - 1, y + photo.height + border - 1], fill=colour)
    img.paste(photo, (x, y))


def gold_rule(draw, y, w=120):
    draw.line([(W / 2 - w / 2, y), (W / 2 + w / 2, y)], fill=H_GOLD, width=3)
    draw.polygon([(W / 2, y - 7), (W / 2 + 7, y), (W / 2, y + 7), (W / 2 - 7, y)], fill=H_GOLD)


def history_footer(draw):
    f = font(F_SANS_BOLD, 22)
    spaced(draw, (W / 2, H - 62), "STOCK AND FOIL", f, H_GOLD_DIM, tracking=7)


def sheet_footer(draw):
    f = font(F_SANS_BOLD, 22)
    spaced(draw, (W / 2, H - 62), "STOCK AND FOIL", f, S_MUTED, tracking=7)


# ---------------------------------------------------------------- history

def history_hero(row, copy):
    img = Image.new("RGB", (W, H), H_BG)
    d = ImageDraw.Draw(img)
    photo = photo_to_width(load_photo(row["id"]), W, max_h=900)
    img.paste(photo, (0, 0))
    y = photo.height
    d.line([(0, y), (W, y)], fill=H_GOLD, width=4)
    room_top = y + 60
    f, lines = fit_text(d, copy["hero_headline"].upper(), F_DISPLAY, 880, 2, 96, MIN_HEADLINE_PX)
    sub_f = font(F_SERIF_IT, 38)
    sub_lines = wrap(d, copy["hero_sub"], sub_f, 860)
    total = block_height(f, len(lines)) + 40 + block_height(sub_f, len(sub_lines), 1.2)
    avail = (H - 120) - room_top
    y = room_top + max(0, (avail - total) // 2)
    y = draw_lines(d, lines, f, y, H_GOLD)
    gold_rule(d, y + 6)
    y += 34
    draw_lines(d, sub_lines, sub_f, y, H_CREAM, gap=1.2)
    history_footer(d)
    return img


def history_hook(row, copy):
    img = Image.new("RGB", (W, H), H_BG)
    d = ImageDraw.Draw(img)
    label_f = font(F_SANS_BOLD, 26)
    spaced(d, (W / 2, 92), copy["hook_label"].upper(), label_f, H_GOLD, tracking=8)
    gold_rule(d, 148, 90)
    f, lines = fit_text(d, copy["hook_headline"], F_DISPLAY_HEAVY, 900, 3, 88, MIN_HEADLINE_PX)
    y = draw_lines(d, lines, f, 190, H_CREAM, gap=1.08)
    sub_f = font(F_SERIF_IT, 38)
    sub_lines = wrap(d, copy["hook_sub"], sub_f, 840)
    y = draw_lines(d, sub_lines, sub_f, y + 24, H_GOLD, gap=1.2)
    # Product photo below, framed in gold
    top = y + 50
    bottom = H - 190
    ph = load_photo(row["id"])
    max_h = bottom - top
    w = min(880, round(max_h * ph.width / ph.height))
    photo = photo_to_width(ph, w, max_h=max_h)
    x = (W - photo.width) // 2
    y_photo = top + (max_h - photo.height) // 2
    paste_framed(img, photo, x, y_photo, 6, H_GOLD)
    cta_f = font(F_SERIF, 36)
    cta = copy["hook_cta"]
    d.text(((W - d.textlength(cta, font=cta_f)) / 2, H - 160), cta, font=cta_f, fill=H_CREAM)
    history_footer(d)
    return img


def history_benefit(row, copy):
    img = Image.new("RGB", (W, H), H_BG)
    d = ImageDraw.Draw(img)
    f, lines = fit_text(d, copy["benefit_headline"].upper(), F_DISPLAY, 880, 3, 92, MIN_HEADLINE_PX)
    y = draw_lines(d, lines, f, 90, H_GOLD)
    gold_rule(d, y + 10)
    y += 44
    sub_f = font(F_SERIF_IT, 40)
    y = draw_lines(d, wrap(d, copy["benefit_sub"], sub_f, 860), sub_f, y, H_CREAM, gap=1.2)
    # Chips
    chips = [c.strip() for c in copy["benefit_chips"].split("|") if c.strip()]
    chip_f = font(F_SANS_BOLD, 26)
    chip_y = H - 210
    widths = [d.textlength(c, font=chip_f) + 48 for c in chips]
    total = sum(widths) + 18 * (len(chips) - 1)
    x = (W - total) / 2
    for c, cw in zip(chips, widths):
        d.rounded_rectangle([x, chip_y, x + cw, chip_y + 58], radius=29, outline=H_GOLD, width=2)
        d.text((x + 24, chip_y + 14), c, font=chip_f, fill=H_GOLD)
        x += cw + 18
    top = y + 50
    bottom = chip_y - 50
    ph = load_photo(row["id"])
    max_h = bottom - top
    w = min(880, round(max_h * ph.width / ph.height))
    photo = photo_to_width(ph, w, max_h=max_h)
    paste_framed(img, photo, (W - photo.width) // 2, top + (max_h - photo.height) // 2, 6, H_GOLD)
    history_footer(d)
    return img


# ---------------------------------------------------------------- spreadsheets

def accent_bar(d, y):
    d.rectangle([W / 2 - 50, y, W / 2 + 50, y + 8], fill=S_GREEN)


def sheet_hero(row, copy):
    img = Image.new("RGB", (W, H), S_BG)
    d = ImageDraw.Draw(img)
    f, lines = fit_text(d, copy["hero_headline"], F_SANS_BLACK, 880, 2, 92, MIN_HEADLINE_PX)
    y = draw_lines(d, lines, f, 90, S_INK, gap=1.08)
    accent_bar(d, y + 18)
    sub_f = font(F_SANS, 36)
    y = draw_lines(d, wrap(d, copy["hero_sub"], sub_f, 860), sub_f, y + 56, S_MUTED, gap=1.3)
    ph = photo_to_width(load_photo(row["id"]), 920)
    top = y + 50
    avail = (H - 130) - top
    if ph.height > avail:
        ph = photo_to_width(load_photo(row["id"]), round(avail * ph.width / ph.height))
    x = (W - ph.width) // 2
    yy = top + (avail - ph.height) // 2
    d.rounded_rectangle([x - 10, yy - 10, x + ph.width + 10, yy + ph.height + 10], radius=18, fill=S_CARD,
                        outline=(225, 222, 214), width=2)
    img.paste(ph, (x, yy))
    sheet_footer(d)
    return img


def sheet_hook(row, copy):
    img = Image.new("RGB", (W, H), S_BG)
    d = ImageDraw.Draw(img)
    label_f = font(F_SANS_BOLD, 26)
    lw = d.textlength(copy["hook_label"].upper(), font=label_f) + 7 * len(copy["hook_label"])
    d.rounded_rectangle([W / 2 - lw / 2 - 26, 80, W / 2 + lw / 2 + 26, 132], radius=26, fill=S_GREEN)
    spaced(d, (W / 2, 91), copy["hook_label"].upper(), label_f, (255, 255, 255), tracking=7)
    f, lines = fit_text(d, copy["hook_headline"], F_SANS_BLACK, 880, 4, 100, MIN_HEADLINE_PX)
    y = draw_lines(d, lines, f, 180, S_INK, gap=1.06)
    sub_f = font(F_SANS, 36)
    y = draw_lines(d, wrap(d, copy["hook_sub"], sub_f, 840), sub_f, y + 24, S_GREEN, gap=1.3)
    top = y + 50
    bottom = H - 190
    ph = load_photo(row["id"])
    max_h = bottom - top
    w = min(880, round(max_h * ph.width / ph.height))
    ph = photo_to_width(ph, w, max_h=max_h)
    x = (W - ph.width) // 2
    yy = top + (max_h - ph.height) // 2
    d.rounded_rectangle([x - 10, yy - 10, x + ph.width + 10, yy + ph.height + 10], radius=18, fill=S_CARD,
                        outline=(225, 222, 214), width=2)
    img.paste(ph, (x, yy))
    cta_f = font(F_SANS_BOLD, 34)
    cta = copy["hook_cta"]
    d.text(((W - d.textlength(cta, font=cta_f)) / 2, H - 160), cta, font=cta_f, fill=S_GREEN)
    sheet_footer(d)
    return img


def sheet_benefit(row, copy):
    img = Image.new("RGB", (W, H), S_BG)
    d = ImageDraw.Draw(img)
    f, lines = fit_text(d, copy["benefit_headline"], F_SANS_BLACK, 880, 3, 92, MIN_HEADLINE_PX)
    y = draw_lines(d, lines, f, 90, S_INK, gap=1.06)
    accent_bar(d, y + 18)
    sub_f = font(F_SANS, 36)
    y = draw_lines(d, wrap(d, copy["benefit_sub"], sub_f, 860), sub_f, y + 56, S_MUTED, gap=1.3)
    chips = [c.strip() for c in copy["benefit_chips"].split("|") if c.strip()]
    chip_f = font(F_SANS_BOLD, 26)
    chip_y = H - 210
    widths = [d.textlength(c, font=chip_f) + 48 for c in chips]
    total = sum(widths) + 18 * (len(chips) - 1)
    x = (W - total) / 2
    for c, cw in zip(chips, widths):
        d.rounded_rectangle([x, chip_y, x + cw, chip_y + 58], radius=29, fill=S_GREEN)
        d.text((x + 24, chip_y + 14), c, font=chip_f, fill=(255, 255, 255))
        x += cw + 18
    top = y + 50
    bottom = chip_y - 50
    ph = load_photo(row["id"])
    max_h = bottom - top
    w = min(900, round(max_h * ph.width / ph.height))
    ph = photo_to_width(ph, w, max_h=max_h)
    px = (W - ph.width) // 2
    yy = top + (max_h - ph.height) // 2
    d.rounded_rectangle([px - 10, yy - 10, px + ph.width + 10, yy + ph.height + 10], radius=18, fill=S_CARD,
                        outline=(225, 222, 214), width=2)
    img.paste(ph, (px, yy))
    sheet_footer(d)
    return img


TEMPLATES = {
    "history": {"hero": history_hero, "hook": history_hook, "benefit": history_benefit},
    "sheet": {"hero": sheet_hero, "hook": sheet_hook, "benefit": sheet_benefit},
}


def family(row):
    return "sheet" if row["type"] == "S" else "history"


def load():
    listings = {r["id"]: r for r in csv.DictReader(open(ROOT / "data/listings.csv", newline=""))}
    copy = {r["id"]: r for r in csv.DictReader(open(ROOT / "data/copy.csv", newline=""))}
    return listings, copy


def save(img, path):
    img.save(path, "PNG", optimize=True)
    if path.stat().st_size > 2_000_000:
        img.convert("P", palette=Image.ADAPTIVE, colors=256).save(path, "PNG", optimize=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", action="store_true")
    ap.add_argument("--only")
    args = ap.parse_args()
    listings, copy = load()
    if args.samples:
        out = ROOT / "samples"
        jobs = [("4626889606", t) for t in ("hero", "hook", "benefit")] + [("4604151412", "benefit")]
    else:
        out = ROOT / "pins"
        ids = [args.only] if args.only else list(listings)
        jobs = [(i, t) for i in ids for t in ("hero", "hook", "benefit")]
    out.mkdir(exist_ok=True)
    for lid, t in jobs:
        row = listings[lid]
        if lid not in copy:
            print("no copy for", lid, "- skipped")
            continue
        img = TEMPLATES[family(row)][t](row, copy[lid])
        p = out / f"{lid}-{t}.png"
        save(img, p)
        print(p.relative_to(ROOT), f"{p.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
