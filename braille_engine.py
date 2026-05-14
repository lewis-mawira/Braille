"""
BrailleSense Engine
Core translation logic: Braille Unicode ↔ English, image preprocessing
"""

import cv2
import numpy as np
from PIL import Image, ImageEnhance
from sklearn.cluster import KMeans
import io
import pybraille

# ─── Braille Unicode ↔ English Maps ──────────────────────────────────────────

BRAILLE_TO_CHAR = {
    '⠁': 'a', '⠃': 'b', '⠉': 'c', '⠙': 'd', '⠑': 'e',
    '⠋': 'f', '⠛': 'g', '⠓': 'h', '⠊': 'i', '⠚': 'j',
    '⠅': 'k', '⠇': 'l', '⠍': 'm', '⠝': 'n', '⠕': 'o',
    '⠏': 'p', '⠟': 'q', '⠗': 'r', '⠎': 's', '⠞': 't',
    '⠥': 'u', '⠧': 'v', '⠺': 'w', '⠭': 'x', '⠽': 'y',
    '⠵': 'z',
    '⠂': ',', '⠒': ':', '⠲': '.', '⠖': '!', '⠦': '?', '⠤': '-',
    chr(0x2800): ' ',
    chr(0x2820): '',    # capital indicator ⠠
    chr(0x283C): '',    # number indicator ⠼
}

NUMBER_MAP = {
    '⠁': '1', '⠃': '2', '⠉': '3', '⠙': '4', '⠑': '5',
    '⠋': '6', '⠛': '7', '⠓': '8', '⠊': '9', '⠚': '0',
}

# (dot_row, dot_col) → bit index  (row: 0=top,1=mid,2=bot; col: 0=left,1=right)
DOT_TO_BIT = {(0,0):0, (1,0):1, (2,0):2, (0,1):3, (1,1):4, (2,1):5}
BRAILLE_BASE = 0x2800


# ─── Text Translation ─────────────────────────────────────────────────────────

def braille_unicode_to_english(braille_text: str) -> str:
    """Braille Unicode string → English text."""
    result = []
    capitalize_next = False
    number_mode = False
    for ch in braille_text:
        if ch == chr(0x2820):
            capitalize_next = True; continue
        if ch == chr(0x283C):
            number_mode = True; continue
        if ch in (chr(0x2800), ' '):
            number_mode = False; result.append(' '); continue
        if number_mode and ch in NUMBER_MAP:
            result.append(NUMBER_MAP[ch]); continue
        letter = BRAILLE_TO_CHAR.get(ch, '?')
        if capitalize_next and letter.isalpha():
            letter = letter.upper()
            capitalize_next = False
        result.append(letter)
    return ''.join(result).strip()


def english_to_braille(text: str) -> str:
    """English text → Braille Unicode."""
    try:
        return pybraille.convertText(text)
    except Exception as e:
        return f"[Conversion error: {e}]"


# ─── Image Processing Pipeline ───────────────────────────────────────────────

def _extract_dots(gray: np.ndarray, y_max_filter: float = None) -> list:
    """
    Detect Braille dots in a grayscale image using Difference-of-Gaussians.
    Dots appear as small bright bumps; DoG isolates them from background.
    """
    blur_small = cv2.GaussianBlur(gray.astype(np.float32), (5, 5), 1.5)
    blur_large = cv2.GaussianBlur(gray.astype(np.float32), (41, 41), 10)
    dog = np.clip(blur_small - blur_large, 0, None)

    if dog.max() == 0:
        return []

    dog_norm = (dog / dog.max() * 255).astype(np.uint8)
    _, binary = cv2.threshold(dog_norm, 30, 255, cv2.THRESH_BINARY)

    # Erode to separate touching dots
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    eroded = cv2.erode(binary, kernel, iterations=2)

    _, _, stats, centroids = cv2.connectedComponentsWithStats(eroded)
    dot_areas = stats[1:, cv2.CC_STAT_AREA]

    dots = []
    for i in range(len(dot_areas)):
        area = float(dot_areas[i])
        cx, cy = float(centroids[i+1][0]), float(centroids[i+1][1])
        if 30 <= area <= 800:
            if y_max_filter is None or cy < y_max_filter:
                dots.append({'x': cx, 'y': cy, 'area': area})
    return dots


def _cluster_y_rows(dots: list, n_lines: int) -> None:
    """K-means cluster dots into y-rows; sets braille_row and dot_row on each dot in place."""
    n_y = max(3, min(n_lines * 3, len(dots) // 3))
    ys = np.array([[d['y']] for d in dots], dtype=np.float32)
    km = KMeans(n_clusters=n_y, random_state=0, n_init=10).fit(ys)
    order = np.argsort(km.cluster_centers_.flatten())
    remap = {old: new for new, old in enumerate(order)}
    for i, d in enumerate(dots):
        row = remap[int(km.labels_[i])]
        d['braille_row'] = row // 3
        d['dot_row'] = row % 3


def _estimate_cell_width(dots: list) -> tuple:
    """
    From dots in braille_row=0, estimate (cell_width, intra_col_gap, x_origin).
    cell_width = left-col-to-right-col gap + right-col-to-next-left-col gap.
    """
    row0 = sorted([d for d in dots if d.get('braille_row') == 0], key=lambda d: d['x'])
    if len(row0) < 4:
        return 90.0, 35.0, (row0[0]['x'] if row0 else 0.0)

    xs = np.array([d['x'] for d in row0])
    diffs = np.diff(xs)
    diffs = diffs[diffs > 3]
    if len(diffs) == 0:
        return 90.0, 35.0, xs[0]

    median_d = np.median(diffs)
    small = diffs[diffs <= median_d * 1.2]
    large = diffs[diffs > median_d * 1.2]
    intra = float(np.median(small)) if len(small) else 35.0
    inter = float(np.median(large)) if len(large) else 56.0
    return intra + inter, intra, float(xs[0])


def _assign_xcols(dots: list) -> None:
    """Assign cell_idx and dot_col to each dot in place using geometry."""
    cell_width, intra_col_gap, x0 = _estimate_cell_width(dots)
    for d in dots:
        rel = d['x'] - x0
        ci = round(rel / cell_width)
        within = rel - ci * cell_width
        d['cell_idx'] = max(0, ci)
        d['dot_col'] = 1 if within > intra_col_gap * 0.5 else 0


def _decode_cells(dots: list) -> str:
    """Build English text from dot cell assignments."""
    if not dots:
        return ""
    lines = []
    for br in sorted(set(d['braille_row'] for d in dots)):
        cell_map: dict = {}
        for d in dots:
            if d['braille_row'] != br:
                continue
            ci = d['cell_idx']
            if ci not in cell_map:
                cell_map[ci] = 0
            bit = DOT_TO_BIT.get((d['dot_row'], d['dot_col']))
            if bit is not None:
                cell_map[ci] |= (1 << bit)
        line = ''.join(
            BRAILLE_TO_CHAR.get(chr(BRAILLE_BASE + cell_map[ci]), '?')
            for ci in sorted(cell_map)
        ).strip()
        if line:
            lines.append(line)
    return '\n'.join(lines)


def _estimate_n_lines(dots: list) -> int:
    """Heuristic: estimate number of Braille text lines from y-spread."""
    if not dots:
        return 1
    ys = [d['y'] for d in dots]
    y_range = max(ys) - min(ys)
    return max(1, round(y_range / 200))


def _annotate(pil_image: Image.Image, dots: list) -> Image.Image:
    """Draw green circles on detected dots for visual confirmation."""
    arr = np.array(pil_image.convert("RGB"))
    for d in dots:
        r = max(int(np.sqrt(d.get('area', 80) / np.pi)), 6)
        cv2.circle(arr, (int(d['x']), int(d['y'])), r, (0, 220, 100), 2)
    return Image.fromarray(arr)


def image_to_braille_text(pil_image: Image.Image) -> tuple:
    """
    Full pipeline: PIL image → dot detection → row/cell clustering → English text.
    Returns (translated_text, annotated_image, dot_count).
    """
    gray = np.array(pil_image.convert("L"))
    y_max = gray.shape[0] * 0.85  # ignore bottom 15% (watermarks/logos)

    dots = _extract_dots(gray, y_max_filter=y_max)

    if len(dots) < 6:
        return (
            "[No Braille dots detected — try better lighting, a flatter surface, or higher contrast]",
            _annotate(pil_image, dots),
            len(dots)
        )

    n_lines = _estimate_n_lines(dots)
    try:
        _cluster_y_rows(dots, n_lines)
    except Exception as e:
        return (f"[Row clustering failed: {e}]", _annotate(pil_image, dots), len(dots))

    _assign_xcols(dots)
    text = _decode_cells(dots)

    if not text.strip() or set(text.replace('\n','').strip()) <= {'?'}:
        text = "[Dots detected but cells could not be decoded — try a straighter, flatter image]"

    return text, _annotate(pil_image, dots), len(dots)


def preprocess_image(pil_image: Image.Image) -> np.ndarray:
    """Return binary DoG image (for debug/display use)."""
    gray = np.array(pil_image.convert("L"))
    b1 = cv2.GaussianBlur(gray.astype(np.float32), (5, 5), 1.5)
    b2 = cv2.GaussianBlur(gray.astype(np.float32), (41, 41), 10)
    dog = np.clip(b1 - b2, 0, None)
    norm = (dog / dog.max() * 255).astype(np.uint8) if dog.max() > 0 else np.zeros_like(gray, dtype=np.uint8)
    _, binary = cv2.threshold(norm, 30, 255, cv2.THRESH_BINARY)
    return binary


# ─── Export Helpers ───────────────────────────────────────────────────────────

def text_to_pdf_bytes(text: str, title: str = "BrailleSense Translation") -> bytes:
    """Generate PDF. Always returns bytes (not bytearray) for Streamlit compatibility."""
    from fpdf import FPDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 12, title, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=12)
    pdf.ln(4)
    pdf.multi_cell(0, 8, text)
    result = pdf.output()
    # fpdf2 ≥2.7 returns bytearray; Streamlit needs bytes
    return bytes(result) if isinstance(result, (bytearray, memoryview)) else result


def image_to_bytes(pil_image: Image.Image, fmt: str = "PNG") -> bytes:
    """Convert PIL Image to bytes for download."""
    buf = io.BytesIO()
    pil_image.save(buf, format=fmt)
    return buf.getvalue()