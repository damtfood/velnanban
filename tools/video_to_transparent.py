"""
Convert an AI-generated Murugan video clip (MP4/MOV/WebM with solid WHITE,
MAGENTA, or GREEN background) into clean transparent animated formats:
  - Animated WebP (transparent, tiny file size, best for Electron/Web/Python)
  - Animated PNG / APNG (lossless transparent)
  - Individual RGBA PNG frames (ready to drop into any desktop pet engine)

Usage:
  python video_to_transparent.py input.mp4 --bg white
  python video_to_transparent.py input.mp4 --bg magenta --height 240 --fps 16
  python video_to_transparent.py input.mp4 --bg green
"""
from __future__ import annotations

import argparse
from collections import deque
from pathlib import Path
import numpy as np
from PIL import Image


def remove_bg_frame(frame: Image.Image, bg: str) -> Image.Image:
    rgba = frame.convert("RGBA")
    arr = np.array(rgba, dtype=np.float32)
    h, w, _ = arr.shape
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]

    if bg == "white":
        sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
        dist = np.sqrt((255 - r) ** 2 + (255 - g) ** 2 + (255 - b) ** 2)
        is_bg = (dist < 42) & (sat < 30)
        bg_rgb = (255.0, 255.0, 255.0)
    elif bg == "magenta":
        dist = np.sqrt((255 - r) ** 2 + g ** 2 + (255 - b) ** 2)
        is_bg = (r > 165) & (b > 165) & (g < 105) & (dist < 130)
        bg_rgb = (255.0, 0.0, 255.0)
    else:  # green
        # Spill-aware chroma key (note: peacock feathers have teal/green!)
        is_bg = (g > 130) & (g > r * 1.32) & (g > b * 1.25)
        dist = np.sqrt(r ** 2 + (255 - g) ** 2 + b ** 2)
        bg_rgb = (0.0, 255.0, 0.0)

    if bg == "white":
        # Flood-fill from borders so eye whites & vibhuti stay solid
        visited = np.zeros((h, w), dtype=bool)
        q = deque()
        for x in range(w):
            for y in (0, h - 1):
                if is_bg[y, x] and not visited[y, x]:
                    visited[y, x] = True
                    q.append((y, x))
        for y in range(h):
            for x in (0, w - 1):
                if is_bg[y, x] and not visited[y, x]:
                    visited[y, x] = True
                    q.append((y, x))
        while q:
            cy, cx = q.popleft()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg[ny, nx]:
                    visited[ny, nx] = True
                    q.append((ny, nx))
        bg_mask = visited
    else:
        bg_mask = is_bg

    alpha = np.where(bg_mask, 0.0, 255.0)
    if bg != "white":
        # Simple edge spill suppression for chroma key
        arr[:, :, 0] = np.where(bg_mask, 0, arr[:, :, 0])
        arr[:, :, 1] = np.where(bg_mask, 0, arr[:, :, 1])
        arr[:, :, 2] = np.where(bg_mask, 0, arr[:, :, 2])
    else:
        # Soft feathering near white edge
        near = np.zeros((h, w), dtype=bool)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            sh = np.zeros((h, w), dtype=bool)
            sy0, sy1 = max(0, -dy), h - max(0, dy)
            sx0, sx1 = max(0, -dx), w - max(0, dx)
            sh[sy0 + dy:sy1 + dy, sx0 + dx:sx1 + dx] = bg_mask[sy0:sy1, sx0:sx1]
            near |= sh
        edge = (~bg_mask) & near & (dist < 110)
        alpha = np.where(edge, np.clip((dist - 20) / 90.0, 0.0, 1.0) * 255.0, alpha)

    arr[:, :, 3] = np.where(alpha < 10, 0, alpha)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert video to transparent Animated WebP + APNG + PNG frames.")
    parser.add_argument("video", help="Path to MP4/MOV/WebM video file")
    parser.add_argument("--bg", choices=["white", "magenta", "green"], default="white", help="Background color to remove")
    parser.add_argument("--height", type=int, default=240, help="Output height in pixels")
    parser.add_argument("--fps", type=int, default=15, help="Output frames per second")
    args = parser.parse_args()

    try:
        import cv2
    except ImportError:
        raise SystemExit("Please install opencv-python first:  pip install opencv-python")

    video_path = Path(args.video)
    out_dir = video_path.parent / f"{video_path.stem}_transparent"
    frames_dir = out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise SystemExit(f"Could not open video: {video_path}")

    src_fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    step = max(1, int(round(src_fps / max(1, args.fps))))

    pil_frames: list[Image.Image] = []
    idx = 0
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        if idx % step == 0:
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(rgb)
            scale = args.height / float(img.height)
            new_w = max(1, int(round(img.width * scale)))
            img = img.resize((new_w, args.height), Image.Resampling.LANCZOS)
            rgba = remove_bg_frame(img, args.bg)
            pil_frames.append(rgba)
            rgba.save(frames_dir / f"frame_{len(pil_frames):03d}.png")
        idx += 1
    cap.release()

    if not pil_frames:
        raise SystemExit("No frames extracted!")

    dur_ms = int(1000 / max(1, args.fps))
    webp_out = out_dir / f"{video_path.stem}.webp"
    apng_out = out_dir / f"{video_path.stem}.png"

    pil_frames[0].save(
        webp_out,
        save_all=True,
        append_images=pil_frames[1:],
        duration=dur_ms,
        loop=0,
        quality=88,
        background=(0, 0, 0, 0),
    )
    pil_frames[0].save(
        apng_out,
        save_all=True,
        append_images=pil_frames[1:],
        duration=dur_ms,
        loop=0,
        disposal=2,
    )
    print(f"Done! {len(pil_frames)} frames exported to: {out_dir}")
    print(f"  - Animated WebP: {webp_out}")
    print(f"  - APNG:          {apng_out}")
    print(f"  - PNG frames:    {frames_dir}")


if __name__ == "__main__":
    main()
