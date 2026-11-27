"""Frames to a looping lossy WebP, without ghosts, spending bytes where the eye rests.

    python encode_webp.py FRAMES_DIR OUT.webp --width 1200 --fps 24 --still 80 --moving 32

Two things ffmpeg's libwebp_anim cannot do, both needed by a long clip with camera moves:

1. No ghosts. libwebp skips pixels that barely changed since the previous frame, so a slow fade is
   never fully cleared and old captions stay faintly visible. Here each pixel is compared with the
   value that was last *sent*, so an error can never build up.
2. Quality per frame. Nearly all bytes go to frames where the whole map moves and nobody can read.
   Those get `moving` quality; holds and small changes get `still`.

Needs only Pillow and NumPy (both come with Manim).
"""

from __future__ import annotations

import argparse
import io
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

MOVING = 0.10           # share of changed pixels that means the camera is moving


def load(path: Path, width: int, corners: list, radius: int) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    if not corners:
        big = Image.new("L", (im.width * 4, im.height * 4), 0)
        ImageDraw.Draw(big).rounded_rectangle([0, 0, big.width - 1, big.height - 1], radius * 4, fill=255)
        corners.append(np.asarray(big.resize(im.size, Image.BOX)))
    return np.asarray(im).astype(np.int16)


def chunk(tag: bytes, data: bytes) -> bytes:
    return tag + len(data).to_bytes(4, "little") + data + b"\0" * (len(data) & 1)


def picture(rgb: np.ndarray, alpha: np.ndarray, quality: int) -> bytes:
    """One frame's image data: Pillow's WebP without its file header. Quality above 100 means lossless."""
    buf = io.BytesIO()
    solid = (alpha == 255).all()
    Image.fromarray(rgb.astype(np.uint8) if solid else np.dstack([rgb.astype(np.uint8), alpha])).save(
        buf, "WEBP", quality=min(quality, 100), lossless=quality > 100, method=6)
    data, out, i = buf.getvalue(), b"", 12
    while i < len(data):
        end = i + 8 + int.from_bytes(data[i + 4:i + 8], "little")
        end += end & 1
        if data[i:i + 4] in (b"ALPH", b"VP8 ", b"VP8L"):
            out += data[i:end]
        i = end
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("frames", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--width", type=int, required=True)
    ap.add_argument("--fps", type=float, required=True)
    ap.add_argument("--radius", type=int, default=0, help="round the corners, transparent outside")
    ap.add_argument("--still", type=int, default=80)
    ap.add_argument("--moving", type=int, default=32)
    ap.add_argument("--at", type=float, help="write only the frame at this second, as a still")
    ap.add_argument("--start", type=float, default=0, help="open the loop at this second: what a reader sees first")
    ap.add_argument("--lossless", action="store_true", help="for flat graphics: no color bleeding, and no larger")
    a = ap.parse_args()
    if a.lossless:
        a.still = a.moving = 101

    files, corners = sorted(a.frames.glob("*.png")), []
    if a.at is not None:
        im = load(files[round(a.at * a.fps)], a.width, corners, a.radius)
        Image.fromarray(np.dstack([im.astype(np.uint8), corners[0]])).save(a.out, **({"optimize": True} if a.out.suffix == ".png" else {"quality": 85, "method": 6}))
        return

    first = round(a.start * a.fps)
    files = files[first:] + files[:first]
    u24 = lambda v: int(v).to_bytes(3, "little")
    frames: list[list] = []                                 # [header without duration, ms, flags, data]
    sent, rough, busy = None, None, 0
    for i, f in enumerate(files):
        now = load(f, a.width, corners, a.radius)
        ms = round((i + 1) * 1000 / a.fps) - round(i * 1000 / a.fps)
        if sent is None:
            sent, rough = now.copy(), np.zeros(now.shape[:2], bool)
            frames.append([(0, 0, now.shape[1], now.shape[0]), ms, picture(now, corners[0], a.still)])
            continue
        new = (now != sent).any(axis=2)
        fast = new.mean() > MOVING
        busy += fast
        if not fast:
            new |= rough                                    # the camera stopped: sharpen what it left
        if not new.any():
            frames[-1][1] += ms
            continue
        rows, cols = np.flatnonzero(new.any(axis=1)), np.flatnonzero(new.any(axis=0))
        top, left = rows[0] & ~1, cols[0] & ~1              # WebP wants even offsets
        box = np.s_[top:rows[-1] + 1, left:cols[-1] + 1]
        alpha = np.zeros(new.shape, np.uint8)
        if fast:                                            # a mask this busy costs more than it saves
            alpha[box] = 255
        else:                                               # whole 8x8 blocks: clean edges, small masks
            pad = new[box]
            h, w = pad.shape
            grid = np.pad(pad, ((0, -h % 8), (0, -w % 8))).reshape(-(-h // 8), 8, -(-w // 8), 8).any(axis=(1, 3))
            alpha[box] = np.where(np.kron(grid, np.ones((8, 8), bool))[:h, :w], 255, 0)
        alpha = np.where(corners[0] == 255, alpha, 0).astype(np.uint8)      # corners never change
        put = alpha > 0
        sent[put] = now[put]
        rough[put] = fast
        frames.append([(left, top, cols[-1] + 1 - left, rows[-1] + 1 - top), ms,
                       picture(now[box], alpha[box], a.moving if fast else a.still)])

    h, w = corners[0].shape
    body = chunk(b"VP8X", bytes([0x12, 0, 0, 0]) + u24(w - 1) + u24(h - 1)) + chunk(b"ANIM", bytes(6))
    for (x, y, fw, fh), ms, data in frames:
        body += chunk(b"ANMF", u24(x // 2) + u24(y // 2) + u24(fw - 1) + u24(fh - 1) + u24(ms) + b"\0" + data)
    a.out.write_bytes(b"RIFF" + (len(body) + 4).to_bytes(4, "little") + b"WEBP" + body)
    print(f"{a.out.name}: {a.out.stat().st_size / 1e6:.2f} MB, {len(files)} frames, {busy} moving")


if __name__ == "__main__":
    main()
