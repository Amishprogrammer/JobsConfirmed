"""
Shared captcha solver: ddddocr.

Ported from provakil/pv/core/helpers/captcha_solver.py. Lazy module-level
singletons for the standard and beta models. When ``expected_length`` is
provided the beta model is consulted in addition to the standard model and
preferred when its length matches.

Public surface:
    solve_captcha(image)                            # simple shortcut
    solve_captcha_with_fallback(image, ...)         # full options
    fetch_and_solve_captcha(session, url, ...)      # fetch + solve
    fetch_and_solve_image_challenge(session, url)   # plain image → text
    extract_image_from_html(html_or_bs, selector)   # CSS selector → bytes
"""
import base64
import re
from functools import lru_cache
from io import BytesIO

from jc_scripts.core.logger import log

try:
    import ddddocr
    from PIL import Image, ImageOps
except ImportError as e:
    ddddocr = None
    Image = None
    ImageOps = None
    log.warning(f"captcha_solver: ddddocr/Pillow not installed ({e}). "
                "solve_captcha() calls will return ''.")


@lru_cache(maxsize=4)
def _get_ddddocr(beta=False, ranged=False):
    """Lazy singletons keyed by (beta, ranged). The ``ranged`` axis exists
    because ddddocr's ``set_ranges`` is sticky and cannot be cleared, so
    ranged calls must use an instance that's never used unranged."""
    if ddddocr is None:
        return None
    return ddddocr.DdddOcr(show_ad=False, beta=beta)


def _classify(img_bytes, charset_ranges=None, beta=False):
    instance = _get_ddddocr(beta=beta, ranged=charset_ranges is not None)
    if instance is None:
        return ""
    if charset_ranges is not None:
        instance.set_ranges(charset_ranges)
    return instance.classification(img_bytes).strip()


def _coerce_to_bytes(img):
    if isinstance(img, (bytes, bytearray)):
        return bytes(img)
    if Image is not None and isinstance(img, Image.Image):
        buf = BytesIO()
        try:
            img.save(buf, format=img.format or "PNG")
        except Exception:
            buf = BytesIO()
            img.convert("RGB").save(buf, format="PNG")
        return buf.getvalue()
    if isinstance(img, str):
        # File path or base64 string
        if img.startswith("data:image"):
            img = img.split(",", 1)[1]
        if re.fullmatch(r"[A-Za-z0-9+/=\s]+", img):
            try:
                return base64.b64decode(img)
            except Exception:
                pass
        with open(img, "rb") as f:
            return f.read()
    if hasattr(img, "shape") and hasattr(img, "dtype"):
        buf = BytesIO()
        Image.fromarray(img).convert("RGB").save(buf, format="PNG")
        return buf.getvalue()
    raise TypeError(f"solve_captcha: unsupported image type {type(img)!r}")


def solve_captcha_with_fallback(img, expected_length=None, charset_ranges=None):
    """Solve a captcha. Applies grayscale + autocontrast (helps case
    discrimination), then runs the std model; with ``expected_length`` set,
    also runs beta and prefers it when length matches. Returns "" on error.

    ``charset_ranges`` is forwarded to ddddocr's ``set_ranges``."""
    if ddddocr is None or Image is None:
        return ""
    try:
        img_bytes = _coerce_to_bytes(img)
        with Image.open(BytesIO(img_bytes)) as im:
            buf = BytesIO()
            ImageOps.autocontrast(im.convert("L")).convert("RGB").save(buf, "PNG")
            img_bytes = buf.getvalue()
    except Exception as e:
        log.error(f"captcha_solver: preprocess failed: {e}")
        return ""

    std = _classify(img_bytes, charset_ranges)
    if expected_length is None:
        return std
    beta = _classify(img_bytes, charset_ranges, beta=True)
    if len(beta) == expected_length:
        return beta
    if len(std) == expected_length:
        return std
    return beta or std


def solve_captcha(img, charset_ranges=None):
    """Shortcut: solve and return text or empty string."""
    return solve_captcha_with_fallback(img, charset_ranges=charset_ranges)


def fetch_and_solve_captcha(session, captcha_url, headers=None,
                            charset_ranges=None, timeout=30):
    """Fetch a captcha image URL via the given session and OCR it.
    Returns ``{"captcha": str}`` on success or ``{}`` on failure."""
    headers = headers or {}
    try:
        response = session.get(captcha_url, headers=headers, timeout=timeout,
                               verify=False)
        response.raise_for_status()
    except Exception as e:
        log.error(f"captcha_solver: fetch failed for {captcha_url}: {e}")
        return {}

    text = solve_captcha_with_fallback(response.content, charset_ranges=charset_ranges)
    if not text:
        return {}
    return {"captcha": text}


def fetch_and_solve_image_challenge(session, image_url, headers=None,
                                     charset_ranges=None, timeout=30):
    """Convenience: fetch image, OCR, return raw text (or '')."""
    result = fetch_and_solve_captcha(session, image_url, headers=headers,
                                      charset_ranges=charset_ranges,
                                      timeout=timeout)
    return result.get("captcha", "")


def extract_image_from_html(html_or_bs, css_selector_or_attr="img::src"):
    """Best-effort: pull a base64-encoded image out of an HTML snippet.
    Returns bytes or None. Useful when the captcha is inlined as
    ``<img src="data:image/png;base64,...">``."""
    try:
        if hasattr(html_or_bs, "find"):
            tag = html_or_bs.find("img")
            src = tag.get("src") if tag else ""
        else:
            m = re.search(r'<img[^>]+src="(data:image[^"]+)"', html_or_bs or "")
            src = m.group(1) if m else ""
        if not src or "base64," not in src:
            return None
        return base64.b64decode(src.split("base64,", 1)[1])
    except Exception as e:
        log.error(f"captcha_solver: extract_image_from_html failed: {e}")
        return None
