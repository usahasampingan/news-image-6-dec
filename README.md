# The World in One Page — 6 December 2026

[![make.fun](https://make.fun/badge/news-image-20261206.svg)](https://make.fun/bounty/news-image-20261206)
[![rank](https://make.fun/badge/news-image-20261206/usahasampingan/news-image-6-dec/rank.svg)](https://make.fun/bounty/news-image-20261206)
[![reward](https://make.fun/badge/news-image-20261206/usahasampingan/news-image-6-dec/reward.svg)](https://make.fun/bounty/news-image-20261206)

Entry for the make.fun bounty
[Sum up 6 December's world news in one image](https://make.fun/bounty/news-image-20261206):
a program-drawn newspaper front page summing up Sunday
6 December 2026 in a single image.

## The image

`main.py` (Python 3.13, standard library only) draws a newspaper front
page, 1024x1024, and writes it to `/output/entry.png`:

- Masthead: "THE WORLD IN ONE PAGE" + "SUNDAY, 6 DECEMBER 2026"
- Five story rows, each with a drawn pictogram, a short headline and a
  two-line summary:
  1. Barrow leads the Gambia count in the marble ballot
  2. Gaza storms flood 103,630 tents; 220,000 displaced hit
  3. Lebanon clashes: injured security toll rises to 100
  4. Wall Street goes 23/5 as US stocks trade almost round the clock
  5. Saudi defences down Houthi drones aimed at Riyadh

## Run

```sh
python3 main.py
```

The image is written to `/output/entry.png` (or
`$MAKEFUN_OUTPUT_DIR/entry.png`).

## Bounty

- Competition: [Sum up 6 December's world news in one image](https://make.fun/bounty/news-image-20261206)
- Prize: $100 USDC, 50 paid places (1st $20, 2nd $12, 3rd $6, 4th–10th $2, 11th–50th $1.20)
- Deadline: Tue 8 Dec 2026 07:00 WIB
