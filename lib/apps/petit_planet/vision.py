"""Multi-scale template matching against templates cropped from 4K screenshots."""

import os

import cv2
import numpy as np

# matching runs at 1/4 of 4K; captures are normalized to that via to_match_size
MATCH_SCALE = 0.25
# tolerated in-game UI scales
UI_SCALES = np.linspace(0.7, 1.3, 13)
ASSETS = os.path.join(os.path.dirname(__file__), "assets")

# matches are tiny; OpenCV's per-core thread pool only steals CPU from the game
cv2.setNumThreads(1)


def resize(img, k):
    return cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)


def to_match_size(img, window_height):
    return resize(img, MATCH_SCALE * 2160 / window_height)


class Match(object):
    def __init__(self, score, scale, template, x, y):
        self.score, self.scale, self.template = score, scale, template
        self.x, self.y = x, y  # match px, relative to the searched image


class Template(object):
    def __init__(self, filename, threshold=0.8, gray=False):
        flags = cv2.IMREAD_GRAYSCALE if gray else cv2.IMREAD_COLOR
        base = resize(cv2.imread(os.path.join(ASSETS, filename), flags), MATCH_SCALE)
        self.gray = gray
        self.threshold = threshold
        self.scaled = [(s, resize(base, s)) for s in UI_SCALES]

    def prepare(self, img, window_height):
        """BGR window capture -> image to match against."""
        if self.gray:
            img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        return to_match_size(img, window_height)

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
