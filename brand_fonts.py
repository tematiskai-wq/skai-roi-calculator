"""Serve SKAI's web fonts inline so browsers need no cross-origin font requests."""

import base64
import hashlib
import logging
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from http.client import HTTPException
from urllib.request import urlopen

import streamlit as st


FONT_ROOT = "https://skai.online/_skai-live/wp-content/themes/skai-custom/assets/fonts"
# Pin the two WOFF2 files used by the SKAI homepage.
FACES = (
    ("Regular", 400, "8f9353a7ba7d1bfebc599e93f2d53ad94124877adff86c7bc8cdbad2c43c6576"),
    ("DemiBold", 600, "42e9a88202200bf1160ab0c5fd3d72b1df139725528b460d3b6f4ad81bf16a19"),
)


@lru_cache(maxsize=len(FACES))
def _font_face(style, weight, digest):
    with urlopen(f"{FONT_ROOT}/TTFirsNeue-{style}.woff2", timeout=4) as response:
        data = response.read(64 * 1024)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected TT Firs Neue {style} file")
    encoded = base64.b64encode(data).decode("ascii")
    return (
        '@font-face{font-family:"TT Firs Neue";'
        f'font-weight:{weight};font-display:swap;'
        f'src:url("data:font/woff2;base64,{encoded}") format("woff2");}}'
    )


@st.cache_data(show_spinner=False, ttl=60)
def font_css():
    """Keep verified faces for the process lifetime. Retry unavailable fonts after a minute."""
    rules = []
    with ThreadPoolExecutor(max_workers=len(FACES)) as pool:
        downloads = [pool.submit(_font_face, *face) for face in FACES]
        for download in downloads:
            try:
                rules.append(download.result())
            except (OSError, HTTPException, ValueError) as exc:
                logging.getLogger(__name__).warning("SKAI font unavailable: %s", exc)
    return "".join(rules)
