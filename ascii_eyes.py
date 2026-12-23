from math import isfinite
from pathlib import Path

import cv2
import numpy as np
import pygame

# ---------- SETTINGS ----------
VIDEO = Path(__file__).resolve().with_name("her_eyes.mp4")
COLS = 144                   # ascii characters per row
FONT_SIZE = 11
BG = (8, 9, 20)              # dark navy background
SHADOW_INK = (160, 127, 130)
INK = (255, 237, 215)        # warm highlights
INTRO = 5.0                  # seconds for the "draw-in" effect
RAMP = " .,:!+?toxO%X@8#"     # dark -> bright
HIDE_BLACKOUTS = True        # hold last frame during black flashes
# ------------------------------

TONES = 64
PADDING = 14


def find_box(path):
    cap = cv2.VideoCapture(str(path))
    frame_size = box = None
    frame_number = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if frame_number % 20 == 0:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                if frame_size is None:
                    frame_size = gray.shape
                x, y, width, height = cv2.boundingRect(cv2.compare(gray, 12, cv2.CMP_GT))
                if width and height:
                    if box is None:
                        box = (y, y + height, x, x + width)
                    else:
                        y0, y1, x0, x1 = box
                        box = (min(y0, y), max(y1, y + height), min(x0, x), max(x1, x + width))
            frame_number += 1
    finally:
        cap.release()

    if frame_size is None:
        raise ValueError(f"Could not read video: {path}")
    height, width = frame_size
    return box if box is not None else (0, height, 0, width)


def load_frames(path, cell_aspect):
    y0, y1, x0, x1 = find_box(path)
    rows = max(1, round(COLS * (y1 - y0) / (x1 - x0) * cell_aspect))
    cap = cv2.VideoCapture(str(path))
    raw, bright = [], []
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not isfinite(fps) or fps <= 0:
            fps = 30
        while True:
            ok, f = cap.read()
            if not ok:
                break
            g = cv2.cvtColor(f[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
            bright.append(g.mean())
            small = cv2.resize(g, (COLS, rows), interpolation=cv2.INTER_AREA)
            raw.append(small)
    finally:
        cap.release()

    if not raw:
        raise ValueError(f"Could not read video: {path}")

    # Use a fixed brightness range so the image does not pulse between frames.
    dark = np.array(bright) < np.median(bright) * 0.4
    good = np.stack([r for r, d in zip(raw, dark) if not d])
    lo, hi = np.percentile(good, (1, 99))
    contrast = max(hi - lo, 1)

    frames, last = [], None
    for gray, is_dark in zip(raw, dark):
        if HIDE_BLACKOUTS and is_dark and last is not None:
            frames.append(last)
            continue
        tone = (gray.astype(np.float32) - lo) / contrast
        # Sharpen features at the character scale and lift detail in the shadows.
        detail = tone - cv2.GaussianBlur(tone, (0, 0), 1.15)
        tone = np.clip(tone + 0.75 * detail, 0, 1) ** 0.8
        last = np.rint(tone * (TONES - 1)).astype(np.uint8).tobytes()
        frames.append(last)
    return frames, fps, rows


def render_glyphs(font):
    glyphs = []
    for level in range(TONES):
        strength = level / (TONES - 1)
        char = RAMP[round(strength * (len(RAMP) - 1))]
        if char == " ":
            glyphs.append(None)
            continue
        color = tuple(
            round(shadow + (highlight - shadow) * strength)
            for shadow, highlight in zip(SHADOW_INK, INK)
        )
        glyphs.append(font.render(char, True, color))
    return glyphs


def main():
    pygame.font.init()
    font = pygame.font.SysFont("consolas,menlo,dejavusansmono", FONT_SIZE)
    cw, ch = font.size("M")[0], font.get_linesize()
    try:
        frames, fps, rows = load_frames(VIDEO, cw / ch)
    except ValueError as error:
        pygame.quit()
        raise SystemExit(f"ASCII Eyes: {error}") from None

    screen = pygame.display.set_mode((COLS * cw + 2 * PADDING, rows * ch + 2 * PADDING))
    pygame.display.set_caption("ASCII Eyes")
    glyphs = render_glyphs(font)

    positions = [
        (PADDING + col * cw, PADDING + row * ch)
        for row in range(rows)
        for col in range(COLS)
    ]
    appear = np.random.default_rng(7).random(len(positions)).tolist()
    cells = list(zip(positions, appear))
    clock = pygame.time.Clock()
    start = pygame.time.get_ticks()
    running = True

    while running:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                running = False

        if not running:
            break

        t = (pygame.time.get_ticks() - start) / 1000
        progress = min(1.0, t / INTRO) if INTRO > 0 else 1.0
        reveal = 1 - (1 - progress) ** 2
        grid = frames[int(t * fps) % len(frames)]

        screen.fill(BG)
        draws = [
            (glyphs[tone], position)
            for tone, (position, appear_at) in zip(grid, cells)
            if glyphs[tone] is not None and appear_at <= reveal
        ]
        screen.blits(draws, doreturn=False)
        pygame.display.flip()
        clock.tick(round(fps))

    pygame.quit()


if __name__ == "__main__":
    main()
