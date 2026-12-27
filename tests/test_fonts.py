import hashlib
import unittest
from io import BytesIO
from unittest.mock import patch

import brand_fonts


class BrandFontsTest(unittest.TestCase):
    def setUp(self):
        brand_fonts.font_css.clear()
        brand_fonts._font_face.cache_clear()
        self.addCleanup(brand_fonts.font_css.clear)
        self.addCleanup(brand_fonts._font_face.cache_clear)

    @patch("brand_fonts.urlopen")
    def test_verified_face_is_embedded_and_cached(self, download):
        download.return_value = BytesIO(b"woff2")
        face = ("Regular", 400, hashlib.sha256(b"woff2").hexdigest())
        css = brand_fonts._font_face(*face)
        self.assertIn('font-family:"TT Firs Neue"', css)
        self.assertIn("font-weight:400", css)
        self.assertIn("data:font/woff2;base64,d29mZjI=", css)
        self.assertEqual(brand_fonts._font_face(*face), css)
        download.assert_called_once()

    @patch("brand_fonts.urlopen", side_effect=[TimeoutError(), BytesIO(b"wrong file")])
    def test_unavailable_or_changed_files_do_not_break_calculator(self, download):
        with self.assertLogs("brand_fonts", level="WARNING"):
            self.assertEqual(brand_fonts.font_css(), "")
        self.assertEqual(brand_fonts.font_css(), "")
        self.assertEqual(download.call_count, 2)
