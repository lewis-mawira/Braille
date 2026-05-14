"""
BrailleSense Engine
Core translation logic: Braille Unicode ↔ English, image preprocessing
"""

import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import io
import pybraille

# ─── Braille Unicode ↔ English Maps ──────────────────────────────────────────

# Standard Grade 1 Braille alphabet (verified against Unicode Braille block)
# Digits share the same dot patterns as letters a-j, prefixed by number indicator ⠼
BRAILLE_TO_CHAR = {
    '⠁': 'a', '⠃': 'b', '⠉': 'c', '⠙': 'd', '⠑': 'e',
    '⠋': 'f', '⠛': 'g', '⠓': 'h', '⠊': 'i', '⠚': 'j',
    '⠅': 'k', '⠇': 'l', '⠍': 'm', '⠝': 'n', '⠕': 'o',
    '⠏': 'p', '⠟': 'q', '⠗': 'r', '⠎': 's', '⠞': 't',
    '⠥': 'u', '⠧': 'v', '⠺': 'w', '⠭': 'x', '⠽': 'y',
    '⠵': 'z',
    # Punctuation
    '⠂': ',', '⠒': ':', '⠲': '.', '⠖': '!', '⠦': '?', '⠤': '-',
    # Special indicators (produce empty string — handled by flags)
    chr(0x2800): ' ',   # Braille space
    chr(0x2820): '',    # capital indicator ⠠
    chr(0x283C): '',    # number indicator ⠼
}

# Digits use same dot patterns as letters a–j (only active after number indicator ⠼)
NUMBER_MAP = {
    '⠁': '1', '⠃': '2', '⠉': '3', '⠙': '4', '⠑': '5',
    '⠋': '6', '⠛': '7', '⠓': '8', '⠊': '9', '⠚': '0',
}

def braille_unicode_to_english(braille_text: str) -> str:
    """Convert Braille Unicode string → English text."""
    result = []
    capitalize_next = False
    number_mode = False

    for ch in braille_text:
        # Capital indicator
        if ch == chr(0x2820):
            capitalize_next = True
            continue

        # Number indicator
        if ch == chr(0x283C):
            number_mode = True
            continue

        # Space resets number mode
        if ch == chr(0x2800) or ch == ' ':
            number_mode = False
            result.append(' ')
            continue

        # In number mode, interpret dot patterns as digits
        if number_mode and ch in NUMBER_MAP:
            result.append(NUMBER_MAP[ch])
            continue

        # Regular letter/punctuation lookup
        letter = BRAILLE_TO_CHAR.get(ch, '?')
        if capitalize_next and letter.isalpha():
            letter = letter.upper()
            capitalize_next = False

        result.append(letter)

    return ''.join(result).strip()


def english_to_braille(text: str) -> str:
    """Convert English text → Braille Unicode using pybraille."""
    try:
        return pybraille.convertText(text)
    except Exception as e:
        return f"[Conversion error: {e}]"


# ─── Image Processing ─────────────────────────────────────────────────────────

def preprocess_image(pil_image: Image.Image) -> np.ndarray:
    """
    Prepare an uploaded image for Braille dot detection.
    Returns a grayscale numpy array, thresholded.
    """
    # Convert to grayscale
    img = pil_image.convert("L")

    # Enhance contrast
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(2.5)

    # Convert to numpy
    arr = np.array(img)

    # Adaptive threshold to handle uneven lighting (common with camera shots)
    binary = cv2.adaptiveThreshold(
        arr, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        blockSize=15,
        C=8
    )

    return binary


def detect_braille_dots(binary_img: np.ndarray) -> list[dict]:
    """
    Detect raised Braille dot positions in a preprocessed binary image.
    Returns list of dot dicts: {x, y, radius}.
    """
    # Use blob detection tuned for Braille dots
    params = cv2.SimpleBlobDetector_Params()
    params.filterByArea = True
    params.minArea = 20
    params.maxArea = 800
    params.filterByCircularity = True
    params.minCircularity = 0.5
    params.filterByConvexity = True
    params.minConvexity = 0.7

    detector = cv2.SimpleBlobDetector_create(params)

    # Invert for blob detection (blobs should be bright)
    inverted = cv2.bitwise_not(binary_img)
    keypoints = detector.detect(inverted)

    dots = [
        {"x": int(kp.pt[0]), "y": int(kp.pt[1]), "radius": int(kp.size / 2)}
        for kp in keypoints
    ]
    return sorted(dots, key=lambda d: (d["y"], d["x"]))


def annotate_image(pil_image: Image.Image, dots: list[dict]) -> Image.Image:
    """Draw detected dot circles on the original image for visual confirmation."""
    arr = np.array(pil_image.convert("RGB"))
    for dot in dots:
        cv2.circle(arr, (dot["x"], dot["y"]), max(dot["radius"], 8), (0, 200, 100), 2)
    return Image.fromarray(arr)


def image_to_braille_text(pil_image: Image.Image) -> tuple[str, Image.Image, int]:
    """
    Full pipeline: image → preprocessed → dot detection → Braille cell grouping → text.
    Returns (translated_text, annotated_image, dot_count).

    NOTE: This is a simulation layer. Real handwritten/embossed dot-to-cell mapping
    requires a trained model. This version works with Braille Unicode images (digital Braille fonts).
    """
    binary = preprocess_image(pil_image)
    dots = detect_braille_dots(binary)
    annotated = annotate_image(pil_image, dots)

    # For digital Braille font images, we can do OCR-style region reading
    # For real embossed paper, the dot grouping below approximates cell layout
    braille_cells = group_dots_into_cells(dots, pil_image.size)

    text = braille_cells if braille_cells else "[No readable Braille detected — try a clearer image]"
    return text, annotated, len(dots)


def group_dots_into_cells(dots: list[dict], img_size: tuple) -> str:
    """
    Group detected dots into 2×3 Braille cells and decode.
    This is a geometric approximation — works best on printed/digital Braille.
    """
    if not dots:
        return ""

    # Estimate cell size from dot spread
    if len(dots) < 2:
        return ""

    ys = sorted(set(d["y"] for d in dots))
    xs = sorted(set(d["x"] for d in dots))

    # Cluster y positions into rows (2 y-positions per cell: top, middle, bottom)
    row_gap = estimate_gap(ys)
    col_gap = estimate_gap(xs)

    if row_gap < 2 or col_gap < 2:
        return ""

    # Map dots to cell positions
    cell_map = {}
    for dot in dots:
        col_idx = round(dot["x"] / col_gap)
        row_idx = round(dot["y"] / row_gap)
        cell_key = (col_idx // 2, row_idx // 3)
        local_col = col_idx % 2
        local_row = row_idx % 3
        dot_num = local_col * 3 + local_row + 1  # dot numbers 1-6
        if cell_key not in cell_map:
            cell_map[cell_key] = set()
        cell_map[cell_key].add(dot_num)

    # Build Braille unicode from dot patterns
    BRAILLE_BASE = 0x2800
    DOT_BITS = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5}
    result = []
    for key in sorted(cell_map.keys()):
        bits = 0
        for dot in cell_map[key]:
            if dot in DOT_BITS:
                bits |= (1 << DOT_BITS[dot])
        result.append(chr(BRAILLE_BASE + bits))

    braille_str = ''.join(result)
    return braille_unicode_to_english(braille_str)


def estimate_gap(positions: list[int]) -> float:
    """Estimate average gap between sorted positions."""
    if len(positions) < 2:
        return 10.0
    gaps = [positions[i+1] - positions[i] for i in range(len(positions)-1) if positions[i+1] - positions[i] > 2]
    return np.median(gaps) if gaps else 10.0


# ─── Export Helpers ───────────────────────────────────────────────────────────

def text_to_pdf_bytes(text: str, title: str = "BrailleSense Translation") -> bytes:
    """Generate a simple PDF from translated text."""
    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 12, title, ln=True)
    pdf.set_font("Helvetica", size=12)
    pdf.ln(4)
    pdf.multi_cell(0, 8, text)
    return pdf.output()


def image_to_bytes(pil_image: Image.Image, fmt: str = "PNG") -> bytes:
    """Convert PIL Image to bytes for download."""
    buf = io.BytesIO()
    pil_image.save(buf, format=fmt)
    return buf.getvalue()
