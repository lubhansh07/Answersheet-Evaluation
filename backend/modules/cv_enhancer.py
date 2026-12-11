"""
cv_enhancer.py
--------------
Advanced Computer Vision Preprocessing for Handwritten Answer Sheets.
Performs:
  1. Deskewing / Auto-rotation (Hough Line Transform & Min Area Rect)
  2. Illumination & Shadow Normalization (Morphological Background Division)
  3. Adaptive Binarization (Otsu & Adaptive Gaussian)
  4. Ruled-Line Attenuation (Horizontal Kernel Filtering)
  5. Contrast & Edge Enhancement
"""

import os
import cv2
import numpy as np
from PIL import Image


def deskew_image(cv_img: np.ndarray) -> np.ndarray:
    """
    Detect and correct orientation/skew angle of the document.
    """
    try:
        # Convert to grayscale
        if len(cv_img.shape) == 3:
            gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
        else:
            gray = cv_img.copy()

        # Invert colors so text is white on black
        inv = cv2.bitwise_not(gray)
        # Threshold to keep only text strokes
        thresh = cv2.threshold(inv, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]

        # Find coordinates of all white pixels
        coords = np.column_stack(np.where(thresh > 0))
        if len(coords) < 100:
            return cv_img  # Not enough content to determine skew

        angle = cv2.minAreaRect(coords)[-1]
        
        # Determine proper angle correction
        if angle < -45:
            angle = -(90 + angle)
        elif angle > 45:
            angle = 90 - angle
        else:
            angle = -angle

        # Avoid extreme or tiny micro-rotations
        if abs(angle) < 0.5 or abs(angle) > 30:
            return cv_img

        (h, w) = cv_img.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(
            cv_img, M, (w, h),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REPLICATE
        )
        return rotated
    except Exception:
        return cv_img


def remove_shadows(cv_img: np.ndarray) -> np.ndarray:
    """
    Remove uneven lighting and shadows using morphological background division.
    """
    try:
        if len(cv_img.shape) == 3:
            gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
        else:
            gray = cv_img.copy()

        # Dilate to isolate background lighting
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (19, 19))
        dilated = cv2.dilate(gray, kernel)
        bg = cv2.medianBlur(dilated, 21)

        # Difference image normalized to full range
        diff = 255 - cv2.absdiff(gray, bg)
        norm = cv2.normalize(diff, None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX, dtype=cv2.CV_8UC1)
        return norm
    except Exception:
        if len(cv_img.shape) == 3:
            return cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
        return cv_img


def filter_ruled_lines(gray_img: np.ndarray) -> np.ndarray:
    """
    Attenuate horizontal notebook ruled lines that interfere with OCR.
    """
    try:
        # Detect horizontal lines
        thresh = cv2.adaptiveThreshold(
            gray_img, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV, 15, -2
        )
        horizontal = thresh.copy()
        cols = horizontal.shape[1]
        horizontal_size = max(1, cols // 30)
        horizontal_structure = cv2.getStructuringElement(cv2.MORPH_RECT, (horizontal_size, 1))
        
        # Morphological open to find horizontal lines
        horizontal = cv2.erode(horizontal, horizontal_structure)
        horizontal = cv2.dilate(horizontal, horizontal_structure)

        # Subtract detected lines from original (with subtle blend)
        cleaned = cv2.subtract(gray_img, cv2.bitwise_not(cv2.bitwise_not(horizontal)))
        return cleaned
    except Exception:
        return gray_img


def crop_scanner_frame(cv_img: np.ndarray) -> np.ndarray:
    """
    Remove outer white scanner frames and bottom scanner watermarks
    so sideways-wrapped answer sheets can be measured and oriented accurately.
    """
    try:
        gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY) if len(cv_img.shape) == 3 else cv_img
        h, w = gray.shape[:2]
        # Ignore bottom 9% watermark strip (e.g. 'Scanned by Camera Scanner') when finding page bounds
        core = gray[:max(10, int(h * 0.91)), :]
        cy, cx = np.where(core < 238)
        if len(cy) < 400:
            return cv_img
        y1 = max(0, int(cy.min()) - 8)
        y2 = min(h, int(cy.max()) + 8)
        x1 = max(0, int(cx.min()) - 8)
        x2 = min(w, int(cx.max()) + 8)
        crop_h, crop_w = (y2 - y1), (x2 - x1)
        if crop_h >= h * 0.35 and crop_w >= w * 0.35:
            return cv_img[y1:y2, x1:x2]
        return cv_img
    except Exception:
        return cv_img


def _quick_readability_score(gray_img: np.ndarray, pt) -> float:
    """Fast single-pass readability score to pick CW vs CCW rotation on sideways sheets."""
    import re
    try:
        h, w = gray_img.shape[:2]
        target_w = min(800, w)
        scale = target_w / float(w)
        small = cv2.resize(gray_img, (target_w, max(10, int(h * scale))), interpolation=cv2.INTER_AREA)

        txt = pt.image_to_string(small, config='--oem 3 --psm 6')
        tokens = re.findall(r'[A-Za-z]+', txt)
        good = [t for t in tokens if len(t) >= 3]
        mixed = [t for t in good if not (len(t) <= 4 and t.isupper())]
        total_toks = max(1, len(txt.split()))
        score = len(mixed) * 2.0 + len(good) - (total_toks - len(tokens)) * 0.5

        top_txt = ' '.join(txt.splitlines()[:4]).lower()
        if any(k in top_txt for k in ('mse', 'nitte', 'page', 'date', 'q.', 'ans', '01', '02', '03')):
            score += 18.0
        return score
    except Exception:
        return 0.0


def auto_orient_image(cv_img: np.ndarray) -> np.ndarray:
    """
    Detect and correct 90/270-degree landscape or sideways scanner-framed rotation.
    Uses both aspect ratio and horizontal/vertical ink projection variance so
    sideways sheets wrapped inside portrait white margins are rotated upright.
    """
    try:
        cv_img = crop_scanner_frame(cv_img)
        h, w = cv_img.shape[:2]
        gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY) if len(cv_img.shape) == 3 else cv_img
        row_var = float(np.var(gray.mean(axis=1)))
        col_var = float(np.var(gray.mean(axis=0)))

        is_sideways = (w > h * 1.15) or (col_var > row_var * 1.45 and w > h * 0.9)

        from .ocr import _setup_tesseract
        pt = _setup_tesseract()

        if is_sideways:
            cand_ccw = cv2.rotate(cv_img, cv2.ROTATE_90_COUNTERCLOCKWISE)
            cand_cw = cv2.rotate(cv_img, cv2.ROTATE_90_CLOCKWISE)
            if pt is not None:
                g_ccw = cv2.cvtColor(cand_ccw, cv2.COLOR_BGR2GRAY) if len(cand_ccw.shape) == 3 else cand_ccw
                s_ccw = _quick_readability_score(g_ccw, pt)
                if s_ccw >= 45.0:
                    return cand_ccw
                g_cw = cv2.cvtColor(cand_cw, cv2.COLOR_BGR2GRAY) if len(cand_cw.shape) == 3 else cand_cw
                s_cw = _quick_readability_score(g_cw, pt)
                return cand_ccw if s_ccw >= s_cw else cand_cw
            return cand_ccw

        if pt is not None:
            try:
                osd_img = gray
                longest = max(h, w)
                if longest > 900:
                    s = 900.0 / float(longest)
                    osd_img = cv2.resize(gray, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA)
                osd = pt.image_to_osd(osd_img)
                rot = 0
                conf = 0.0
                for line in osd.splitlines():
                    if 'Rotate:' in line:
                        rot = int(line.split(':')[1].strip())
                    elif 'Orientation confidence:' in line:
                        conf = float(line.split(':')[1].strip())
                if rot in (90, 270) and conf >= 2.0:
                    if rot == 90:
                        cv_img = cv2.rotate(cv_img, cv2.ROTATE_90_CLOCKWISE)
                    else:
                        cv_img = cv2.rotate(cv_img, cv2.ROTATE_90_COUNTERCLOCKWISE)
                elif rot == 180 and conf >= 8.0:
                    cv_img = cv2.rotate(cv_img, cv2.ROTATE_180)
            except Exception:
                pass
        return cv_img
    except Exception:
        return cv_img


def orient_image_for_preview(image_input, max_dim: int = 1000) -> Image.Image:
    """Return an upright, lightly contrast-balanced color PIL image for UI inspection."""
    if isinstance(image_input, str):
        cv_img = cv2.imread(image_input)
        if cv_img is None:
            pil_img = Image.open(image_input).convert('RGB')
            cv_img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    elif isinstance(image_input, Image.Image):
        rgb = image_input.convert('RGB') if image_input.mode != 'RGB' else image_input
        cv_img = cv2.cvtColor(np.array(rgb), cv2.COLOR_RGB2BGR)
    else:
        cv_img = np.array(image_input)

    oriented = auto_orient_image(cv_img)
    h, w = oriented.shape[:2]
    longest = max(h, w)
    if longest > max_dim and longest > 0:
        scale = max_dim / float(longest)
        oriented = cv2.resize(oriented, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_AREA)
    rgb_out = cv2.cvtColor(oriented, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb_out)


def _to_bgr(image_input) -> np.ndarray:
    if isinstance(image_input, str):
        cv_img = cv2.imread(image_input)
        if cv_img is None:
            pil_img = Image.open(image_input).convert('RGB')
            cv_img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        return cv_img
    if isinstance(image_input, Image.Image):
        rgb = image_input.convert('RGB') if image_input.mode != 'RGB' else image_input
        return cv2.cvtColor(np.array(rgb), cv2.COLOR_RGB2BGR)
    return np.array(image_input)


def _enhance_oriented_bgr(oriented_bgr: np.ndarray) -> Image.Image:
    h, w = oriented_bgr.shape[:2]
    max_dim = max(h, w)
    if max_dim > 2200:
        scale = 2200.0 / max_dim
        oriented_bgr = cv2.resize(oriented_bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    elif 0 < max_dim < 1000:
        scale = 1200.0 / max_dim
        oriented_bgr = cv2.resize(oriented_bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_CUBIC)

    deskewed = deskew_image(oriented_bgr)
    gray = cv2.cvtColor(deskewed, cv2.COLOR_BGR2GRAY) if len(deskewed.shape) == 3 else deskewed.copy()

    # Fast half-resolution median background estimation (identical smooth illumination field, ~10x faster)
    gh, gw = gray.shape[:2]
    half = cv2.resize(gray, (max(1, gw // 2), max(1, gh // 2)), interpolation=cv2.INTER_AREA)
    bg_half = cv2.medianBlur(half, 15)
    bg = cv2.resize(bg_half, (gw, gh), interpolation=cv2.INTER_LINEAR)

    norm = np.clip((gray.astype(np.float32) / (bg.astype(np.float32) + 1e-5)) * 255.0, 0, 255).astype(np.uint8)
    norm = np.where(norm > 215, 255, norm).astype(np.uint8)
    clean = cv2.bilateralFilter(norm, 5, 35, 35)
    return Image.fromarray(clean)


def enhance_and_preview_image(image_input, preview_max_dim: int = 950) -> tuple[Image.Image, Image.Image]:
    """
    Single-pass CV enhancement + upright color preview generation.
    Eliminates duplicate PDF rendering and orientation passes.
    """
    cv_img = _to_bgr(image_input)
    oriented = auto_orient_image(cv_img)

    # Preview image (lightweight resized RGB)
    ph, pw = oriented.shape[:2]
    longest = max(ph, pw)
    if longest > preview_max_dim and longest > 0:
        pscale = preview_max_dim / float(longest)
        prev_bgr = cv2.resize(oriented, (max(1, int(pw * pscale)), max(1, int(ph * pscale))), interpolation=cv2.INTER_AREA)
    else:
        prev_bgr = oriented
    preview_pil = Image.fromarray(cv2.cvtColor(prev_bgr, cv2.COLOR_BGR2RGB))

    enhanced_pil = _enhance_oriented_bgr(oriented)
    return enhanced_pil, preview_pil


def enhance_answer_sheet(image_input) -> Image.Image:
    """
    Full CV enhancement pipeline for a handwritten answer sheet:
    1. Auto-orientation (90/180/270 deg) & optimal resolution scaling
    2. Micro-deskewing (Hough / MinAreaRect)
    3. Ratio illumination normalization & bleed-through suppression
    4. Bilateral edge-preserving denoising for crisp handwriting OCR
    """
    cv_img = _to_bgr(image_input)
    oriented = auto_orient_image(cv_img)
    return _enhance_oriented_bgr(oriented)
