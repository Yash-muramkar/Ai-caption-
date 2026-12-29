from PIL import Image

try:
    import pytesseract
except Exception:
    pytesseract = None

try:
    import easyocr
except Exception:
    easyocr = None

if pytesseract is not None:
    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Reader ek baar initialize hoga — slow first time but then fast
reader = None


def get_reader():
    global reader
    if reader is None and easyocr is not None:
        reader = easyocr.Reader(['en','hi'], gpu=False)
    return reader


def extract_text(image_path):
    try:
        img = Image.open(image_path)
        if pytesseract is None:
            return ""
        # Fast pre-check — agar image bahut simple hai toh skip
        text = pytesseract.image_to_string(img, config='--psm 11').strip()
        if text:
            return text
        return ""
    except Exception as e:
        print(f"❌ OCR failed: {e}")
        return ""

# def extract_text(image_path):
#     try:
#         result = get_reader().readtext(image_path, detail=0, paragraph=True)
#         text = "\n".join(result).strip()
#         if text:
#             print("✅ EasyOCR success")
#             return text
#         else:
#             return _tesseract_fallback(image_path)
#     except Exception as e:
#         print(f"❌ EasyOCR failed: {e}")
#         return _tesseract_fallback(image_path)


def _tesseract_fallback(image_path):
    try:
        img = Image.open(image_path)
        text = pytesseract.image_to_string(img)
        print("✅ Tesseract fallback")
        return text.strip()
    except Exception as e:
        print(f"❌ Tesseract also failed: {e}")
        return ""