# ASCII Eyes

Turns a video into a live ASCII animation using Python and pygame. The characters draw in at the start, like a line-art reveal, then play the video frame by frame.

## Project structure

```
ascii-eyes/
├── ascii_eyes.py
├── her_eyes.mp4
├── README.md
└── requirements.txt
```

## Setup

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Run

```sh
.venv/bin/python ascii_eyes.py
```

The script loads `her_eyes.mp4` from beside `ascii_eyes.py` and loops the animation. Press **Esc** to close the window.

## Settings

Edit the block at the top of `ascii_eyes.py`:

| Setting | What it does |
|---|---|
| `VIDEO` | Path to the input video |
| `COLS` | ASCII characters per row (higher = more detail) |
| `FONT_SIZE` | Size of each character |
| `BG` | Background color |
| `SHADOW_INK` / `INK` | Character colors in shadows and highlights |
| `INTRO` | Seconds for the draw-in effect |
| `RAMP` | Characters used, dark to bright |
| `HIDE_BLACKOUTS` | Holds the last frame during black flashes in the video |

## How it works

1. Finds and crops away the black bars around the video.
2. Shrinks each frame to a character grid, sharpens local detail, and uses a consistent brightness range across the clip.
3. Maps brightness to a character and an ink shade. Pygame draws the characters in over `INTRO` seconds.
