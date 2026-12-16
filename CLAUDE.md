# Stock and Foil pin factory

This repo turns Billy's Etsy listings (shop: StockAndFoil, UK) into Pinterest pins and CSV files for Pinterest's "Bulk create Pins" tool. The repo is public: Pinterest fetches each pin image from its raw.githubusercontent.com URL on `main`.

## Who reads what
Billy is not a developer. Explain in plain words. Show results as images, not code.

## Billy's writing style (all text he reads, and all pin text)
- No adverbs.
- No em dashes.
- Active voice.
- Short.

## Files
- `data/listings.csv`: the listing table. Columns: `id, type, price, name, image_key`.
  - `type`: P = printed poster, D = digital printable, S = spreadsheet.
  - `image_key`: `A/B_C` from the Etsy image URL `https://i.etsystatic.com/68809041/r/il/{A}/{B}/il_fullxfull.{B}_{C}.jpg`.
- `data/copy.csv`: all wording on the pins, one row per listing. Columns: `hero_headline, hero_sub, hook_label, hook_headline, hook_sub, hook_cta, benefit_headline, benefit_sub, benefit_chips` (chips split by `|`).
- `facts.md`: every history fact used in a hook pin, with a source. Add a line here for any new fact.
- `source/{id}.jpg`: listing photos from Etsy.
- `fonts/`: Cinzel, EB Garamond, Inter (SIL Open Font License, licence file in each folder, from the @fontsource npm packages).
- `scripts/download_images.py`: fetches missing photos into `source/`. Needs network access to `i.etsystatic.com`.
- `scripts/render.py`: draws the pins. `--samples` writes to `samples/`; no flag writes every pin to `pins/`; `--only ID` does one listing.
- `pins/{id}-{template}.png`: finished pins. Templates: `hero`, `hook`, `benefit`.
- `samples/`: design samples Billy approved before the full build.
- `scripts/build_csv.py`: schedules the pins, writes the three upload files and runs every check. It stops with a list of problems if a check fails. Settings at the top: `START`, `END`, `BATCH_CUTOFF`, `BATCHES` (file, upload date, date range), `TEST_PINS` (the 3 test pins and their fixed days), `LAST_MINUTE_UNTIL`. Topics, boards, keywords and spreadsheet descriptions also live there.

## Upload files and dates (Pinterest schedules pins up to 30 days ahead)
| File | Pins dated | Upload on |
|---|---|---|
| `pins-test.csv` | 18 to 21 Dec 2026 (3 pins) | 17 Dec 2026, first |
| `pins-batch-1.csv` | 22 Dec 2026 to 14 Jan 2027 | 17 Dec 2026, after the test |
| `pins-batch-2.csv` | 15 Jan to 31 Jan 2027 | 2 Jan 2027 |

No file shares a pin with another. The cut-off date is `BATCH_CUTOFF` (15 Jan 2027). The build fails if any pin sits more than 30 days after its file's upload date, or on or before the upload day.

## Design rules
- 1000 x 1500 px PNG, under 2 MB.
- Headline 70 px or larger, 7 words or fewer. No prices on images. No clutter. High contrast.
- History (posters and printables): near-black background, warm gold, Cinzel headlines, EB Garamond italic sub-lines.
- Spreadsheets: light background, one green accent, Inter.
- Hero: listing photo large, headline, small "Stock and Foil" footer.
- Hook: myth-busting fact (history) or money problem (spreadsheet) in big type, product photo below.
- Benefit: posters "A gift for the history lover"; printables "Print it tonight. Frame it tomorrow."; spreadsheets the problem they solve.
- Only state facts we are sure of. One fact per pin. Log each in `facts.md`.
- Use "an" before a vowel sound ("an Alexander the Great", "an Ottoman Empire"). The build fails on "A A", "A E", "A I", "A O", "A U" at a word start, and on "a" before a capital A, E, I or O. Write "This UK..." not "A UK..." at the start of a sentence.
- Printable gift pins say "last-minute" only up to 24 Dec (`LAST_MINUTE_UNTIL`). Later pins say "A history gift that needs no delivery." The build checks this.
- Tax pins: the spreadsheets cover the 2026/27 tax year. The 31 January 2027 deadline is for 2025/26. Never imply a tracker helps with that deadline. Pitch it as "start next year's records". Tax facts: online Self Assessment deadline 31 January; £1,000 trading allowance; 45p a mile for the first 10,000 business miles (always say both together).
- Text wrapping keeps numbers with their units ("AD 117", "31 January") and avoids a lone word on the last line.
- Poster claims allowed: printed matte poster, free delivery to UK, US and EU. Printable claims: instant download. Spreadsheet claims: Excel and Google Sheets.

## Pinterest CSV rules (`pins.csv`, `pins-test.csv`)
- Columns in this order: `Title, Media URL, Pinterest board, Thumbnail, Description, Link, Publish date, Keywords`.
- Max 200 rows per file. `pins-test.csv` holds 3 rows for a trial upload: Fall of Rome printable hero, Mongol printable gift pin, Roman map printable hook. Each sits 7 or more days from its listing's other pins.
- Title: 100 characters max, keyword first.
- Media URL: `https://raw.githubusercontent.com/boardgamers2026/stock-and-foil-pins/main/pins/{file}.png`.
- Board: one of "History Posters", "History Map Prints", "Printable History Wall Art", "History Gifts", "UK Budget Planner", "UK Side Hustle Tools".
- Thumbnail: blank.
- Description: 500 characters max, natural sentences, main keywords, no hashtag spam, no em dashes.
- Link: `https://www.etsy.com/uk/listing/{id}`.
- Publish date: UTC, format `YYYY-MM-DDTHH:MM:SS`. Current run: test pins 18 to 21 Dec 2026, then 90 pins from 22 Dec 2026 to 31 Jan 2027, 2 or 3 a day, 07:00 to 21:00 UK time (UK time equals UTC in winter). Never two pins for one listing within 7 days. Spreadsheet pins all fall in January.
- Boards: map posters to "History Map Prints", timeline posters to "History Posters", poster gift pins to "History Gifts", printables to "Printable History Wall Art", the two budget sheets to "UK Budget Planner", the other sheets to "UK Side Hustle Tools".
- Keywords: 3 to 5, comma-separated.

## Add a new listing and rebuild
1. Add a row to `data/listings.csv`.
2. Add a row to `data/copy.csv` (and any new fact to `facts.md`).
3. `python3 scripts/download_images.py`
4. `python3 scripts/render.py --only {id}` and check the three images.
5. `python3 scripts/build_csv.py` (add the listing's topic to `TOPICS`, or its entry to `SHEETS` for a spreadsheet). It must print "All checks passed."
6. Commit and push to `main` so the image URLs go live.
