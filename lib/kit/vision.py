"""Template matching and image helpers (OpenCV).

Two styles:
 - `Template`: multi-scale matching of templates cropped from 4K screenshots against window
   captures (Petit Planet style, TM_CCOEFF_NORMED).
 - `find`/`find_all`/`confidence`: alpha-masked matching at 1:1 scale (GW2 style, TM_CCORR_NORMED).
"""

import cv2
import numpy as np

# matches are tiny; OpenCV's per-core thread pool only steals CPU from the game
cv2.setNumThreads(1)

# matching runs at 1/4 of 4K; captures are normalized to that via to_match_size
MATCH_SCALE = 0.25
REF_HEIGHT = 2160
# tolerated in-game UI scales
UI_SCALES = np.linspace(0.7, 1.3, 13)


def load(path, flags=cv2.IMREAD_UNCHANGED):
    img = cv2.imread(path, flags)
    if img is None:
        raise FileNotFoundError(path)
    return img


def resize(img, k):
    return cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)


class Match(object):
    def __init__(self, score, scale, template, x, y):
        self.score, self.scale, self.template = score, scale, template
        self.x, self.y = x, y  # match px, relative to the searched image


class Template(object):
    """A template (file path or image) matched at several UI scales.

    The template is stored at `match_scale` of its (reference height) size; captures are
    normalized to that with `prepare(img, window_height)`.
    """

    def __init__(self, path_or_img, threshold=0.8, gray=False, scales=UI_SCALES,
                 match_scale=MATCH_SCALE, ref_height=REF_HEIGHT):
        if isinstance(path_or_img, str):
            path_or_img = load(path_or_img, cv2.IMREAD_GRAYSCALE if gray else cv2.IMREAD_COLOR)
        elif gray and path_or_img.ndim == 3:
            path_or_img = cv2.cvtColor(path_or_img, cv2.COLOR_BGR2GRAY)
        base = resize(path_or_img, match_scale)
        self.gray = gray
        self.threshold = threshold
        self.match_scale = match_scale
        self.ref_height = ref_height
        self.scaled = [(s, resize(base, s)) for s in scales]

    def prepare(self, img, window_height):
        """BGR window capture -> image to match against."""
        if self.gray and img.ndim == 3:
            img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        return resize(img, self.match_scale * self.ref_height / window_height)

    def find(self, img, scaled=None):
        """Best Match above threshold over (scale, template) pairs, or None."""
        best = None
        for s, t in scaled or self.scaled:
            if t.shape[0] > img.shape[0] or t.shape[1] > img.shape[1]:
                continue
            _, score, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(img, t, cv2.TM_CCOEFF_NORMED))
            if score >= self.threshold and (best is None or score > best.score):
                best = Match(score, s, t, x, y)
        return best


# alpha-masked 1:1 matching ----------------------------------------------------------------------
def make_mask(img):
    """3-channel mask from the alpha channel of a BGRA image."""
    alpha = cv2.cvtColor(img, cv2.COLOR_RGB2RGBA)[:, :, 3]
    return cv2.merge((alpha, alpha, alpha))


def confidence(img, template, mask=None, threshold=0.0):
    """All [x, y, score] positions scoring >= threshold, best first (TM_CCORR_NORMED)."""
    if mask is None:
        mask = cv2.cvtColor(make_mask(template), cv2.COLOR_BGRA2BGR)
    if template.ndim == 3 and template.shape[2] == 4:
        template = cv2.cvtColor(template, cv2.COLOR_BGRA2BGR)
    res = cv2.matchTemplate(img, template, cv2.TM_CCORR_NORMED, None, mask)
    ys, xs = np.where(res >= threshold)
    results = [[x, y, res[y, x]] for y, x in zip(ys, xs)]
    results.sort(key=lambda r: r[2], reverse=True)
    return results


def find(needle, haystack, mask=None, min_conf=0.9, anchor="center"):
    """(x, y) of the best match of `needle` in `haystack`, or None."""
    results = confidence(haystack, needle, mask, min_conf)
    if not results:
        return None
    x, y, _ = results[0]
    if anchor == "center":
        x, y = x + needle.shape[1] / 2, y + needle.shape[0] / 2
    return int(x), int(y)


def find_all(needle, haystack, mask=None, min_conf=0.9, anchor="center"):
    """(x, y) of every match, best first, dropping ones closer than half the needle height."""
    results = []
    for x, y, _ in confidence(haystack, needle, mask, min_conf):
        if anchor == "center":
            x, y = int(x + needle.shape[1] / 2), int(y + needle.shape[0] / 2)
        r = needle.shape[0] * 0.5
        if not any(abs(x - rx) < r and abs(y - ry) < r for rx, ry in results):
            results.append((int(x), int(y)))
    return results


def slice_img(img, a, b):
    """Crop to the rect with corners a=(x1, y1), b=(x2, y2), clamped to the image."""
    height, width = img.shape[:2]
    x1, y1 = max(0, a[0]), max(0, a[1])
    x2, y2 = min(width, b[0]), min(height, b[1])
    return img[y1:y2, x1:x2]


def diff(img1, img2):
    """Percentage of differing values between two same-sized images."""
    if img1 is None or img2 is None:
        raise ValueError("could not load one or both images")
    if img1.shape != img2.shape:
        raise ValueError("images have different dimensions")
    return np.count_nonzero(cv2.absdiff(img1, img2)) / img1.size * 100
