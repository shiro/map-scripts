"""OCR through the `tesseract` CLI (no python dependencies besides OpenCV).

Page segmentation modes (`psm`): 7 = one line (default), 8 = one word, 6 = a block, 13 = raw line.
"""

import re
import shutil
import subprocess

import cv2


def available():
    return shutil.which("tesseract") is not None


def text(img, psm=7, whitelist=None, lang="eng", scale=1.0, invert=False, threshold=None):
    """Recognized text of an image (BGR/gray numpy array), stripped.

    `scale` resizes first (small UI text reads better at 2-3x), `invert` flips light/dark,
    `threshold` (0-255) binarizes.
    """
    if not available():
        raise RuntimeError("tesseract is not installed (not in PATH)")
    if img.ndim == 3:
        img = cv2.cvtColor(img, cv2.COLOR_BGRA2GRAY if img.shape[2] == 4 else cv2.COLOR_BGR2GRAY)
    if scale != 1.0:
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    if invert:
        img = cv2.bitwise_not(img)
    if threshold is not None:
        _, img = cv2.threshold(img, threshold, 255, cv2.THRESH_BINARY)
    ok, png = cv2.imencode(".png", img)
    if not ok:
        raise RuntimeError("could not encode image")
    cmd = ["tesseract", "stdin", "stdout", "--psm", str(psm), "-l", lang]
    if whitelist:
        cmd += ["-c", "tessedit_char_whitelist=" + whitelist]
    out = subprocess.run(cmd, input=png.tobytes(), capture_output=True, check=True).stdout
    return out.decode("utf-8", "replace").strip()


def number(img, **kw):
    """Integer in the image (separators like , . and spaces ignored), or None."""
    kw.setdefault("whitelist", "0123456789,. ")
    digits = re.sub(r"\D", "", text(img, **kw))
    return int(digits) if digits else None


def lines(img, **kw):
    """Non-empty lines of text in a multi-line image."""
    kw.setdefault("psm", 6)
    return [ln.strip() for ln in text(img, **kw).splitlines() if ln.strip()]
