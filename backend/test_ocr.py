"""
test_ocr.py
-----------
Test script to verify EasyOCR is working correctly.
Run from the backend directory: python test_ocr.py
"""
from PIL import Image, ImageDraw, ImageFont
import os

# ── Step 1: Create a synthetic "handwritten" test image ──────────────
print("Creating test image...")

img = Image.new('RGB', (600, 200), color=(255, 255, 255))
draw = ImageDraw.Draw(img)

# Try to load a font, fall back to default
try:
    font = ImageFont.truetype("arial.ttf", 28)
except Exception:
    font = ImageFont.load_default()

test_text = "Machine learning is a subset of AI."
draw.text((30, 80), test_text, fill=(20, 20, 20), font=font)

test_image_path = os.path.join(os.path.dirname(__file__), 'uploads', 'ocr_test.png')
os.makedirs(os.path.dirname(test_image_path), exist_ok=True)
img.save(test_image_path)
print(f"Test image saved: {test_image_path}")

# ── Step 2: Run OCR ──────────────────────────────────────────────────
print("\nRunning OCR extraction...")
from modules.ocr import extract_text_from_image, get_ocr_status

status = get_ocr_status()
print(f"OCR Status: {status}")

result = extract_text_from_image(test_image_path)

print(f"\n=== OCR RESULT ===")
print(f"Success    : {result['success']}")
print(f"Engine     : {result.get('engine', 'N/A')}")
print(f"Extracted  : {result.get('text', '')}")
print(f"Confidence : {result.get('confidence', 0)}%")
print(f"Words      : {result.get('word_count', 0)}")

if not result['success']:
    print(f"Error      : {result.get('error', '')}")

# Clean up
try:
    os.remove(test_image_path)
except Exception:
    pass
