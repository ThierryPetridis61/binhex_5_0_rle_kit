"""Tests for the BinHex 5.0 RLE decoder.

These tests pin down the two run kinds (literal escape and repeat) and
the strict truncation behaviour.  They deliberately avoid inventing any
behaviour the decoder does not claim: there is no encoder here, so the
inputs are hand-built byte strings.
"""

import unittest

from binhex_5_0_rle_kit import RLEError, decode


class DecodeTests(unittest.TestCase):
    def test_empty_input(self):
        self.assertEqual(decode(b""), b"")

    def test_plain_bytes_pass_through(self):
        # Bytes without the high bit set and not 0x00 are literals.
        self.assertEqual(decode(b"hello"), b"hello")
        self.assertEqual(decode(bytes(range(1, 0x80))), bytes(range(1, 0x80)))

    def test_literal_escape(self):
        # 0x00 introduces exactly one literal byte, even a high one.
        self.assertEqual(decode(b"\x00\xff"), b"\xff")
        self.assertEqual(decode(b"\x00\x00"), b"\x00")
        self.assertEqual(decode(b"a\x00\x80b"), b"a\x80b")

    def test_repeat_run(self):
        # Lead 0x80 repeats the next byte once (count = 0x00 + 1).
        self.assertEqual(decode(b"\x80Z"), b"Z")
        # Lead 0x83 repeats four times.
        self.assertEqual(decode(b"\x83Z"), b"ZZZZ")
        # Lead 0xFF repeats 128 times.
        self.assertEqual(decode(b"\xffZ"), b"Z" * 128)

    def test_repeat_of_high_byte(self):
        # The payload of a repeat may itself have the high bit set.
        self.assertEqual(decode(b"\x81\xfe"), b"\xfe\xfe")

    def test_mixed_stream(self):
        stream = b"ab\x82c\x00\xff\x80d"
        # a b ccc \xff d
        self.assertEqual(decode(stream), b"abccc\xffd")

    def test_truncated_literal_escape(self):
        with self.assertRaises(RLEError):
            decode(b"\x00")
        with self.assertRaises(RLEError):
            decode(b"abc\x00")

    def test_truncated_repeat(self):
        with self.assertRaises(RLEError):
            decode(b"\x80")
        with self.assertRaises(RLEError):
            decode(b"abc\x83")

    def test_type_error_on_non_bytes(self):
        with self.assertRaises(TypeError):
            decode("not bytes")
        with self.assertRaises(TypeError):
            decode(123)

    def test_bytearray_and_memoryview_accepted(self):
        self.assertEqual(decode(bytearray(b"\x82Z")), b"ZZZ")
        self.assertEqual(decode(memoryview(b"\x82Z")), b"ZZZ")

    def test_error_is_value_error(self):
        # RLEError subclasses ValueError so callers that catch ValueError
        # still catch malformed streams.
        self.assertTrue(issubclass(RLEError, ValueError))


if __name__ == "__main__":
    unittest.main()
