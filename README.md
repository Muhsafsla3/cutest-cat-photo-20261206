# Milo's Sunny Hello — Cutest Cat Photo Contest

![make.fun](https://img.shields.io/badge/make.fun-Cutest%20Cat%20Photo%20Contest-orange)
![entry](https://img.shields.io/badge/entry-1024x1024%20PNG-blue)

A cute hand-drawn-style illustration of Milo, a chubby orange tabby kitten,
sitting front and centre, waving one little paw at the viewer with a red bow
tie, huge round eyes, and a sunny "Milo says hi!" caption at the bottom.

The whole picture is drawn by the program — no photo, no external assets.
`main.py` (Python 3.13 standard library only, no network) paints the kitten
with simple filled shapes and a hand-written 5x7 bitmap font, then encodes
the 1024x1024 PNG by hand (zlib + CRC32, filter 0 per row). The output is
fully deterministic: the same bytes on every run.

## Run

```sh
python3 main.py
# writes entry.png to $MAKEFUN_OUTPUT_DIR (default /output)
```

## Files

- `main.py` — draws the kitten and writes `entry.png`
- `prompt.txt` — the original prompt for this entry
- `owner.json` — payout wallet

---

Referral: q57gty39
