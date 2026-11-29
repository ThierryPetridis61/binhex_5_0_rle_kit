# binhex_5_0_rle_kit

Decodes the run-length encoding fork used in BinHex 5.0 files, where a
lead byte introduces repeated or literal sequences.

```python
from binhex_5_0_rle_kit import decode, RLEError

# A repeat lead of 0x82 repeats the next byte three times, and 0x00
# escapes a literal 0xFF.
decode(b"ab\x82c\x00\xff")
# b'abccc\xff'

try:
    decode(b"\x80")  # repeat lead with no payload
except RLEError:
    pass
```

## Why this exists

BinHex 5.0 stores a file's data fork as a byte stream that has already
been run-length encoded.  The encoding is tiny and has no header, so a
decoder is a few lines of loop.  The awkward part is not the loop, it is
the boundary between the two run kinds: the high bit of the lead byte
selects repeat, and a zero lead byte is an escape for a literal that
would otherwise be mistaken for a repeat lead.  A decoder that gets the
count arithmetic off by one, or that treats a truncated run as a short
buffer, produces plausible-but-wrong output that only shows up later as
a checksum failure.

This library makes one decision on the ambiguous point: **truncated
input is an error, not a short result.**  The BinHex reader already has
the whole fork in memory and knows its length, so a run that promises a
payload byte past the end means the stream is corrupt.  Raising
`RLEError` (a `ValueError`) surfaces that immediately instead of
returning a quietly truncated buffer.

## The edge you will hit

The repeat count is encoded as `lead & 0x7F`, then plus one.  That means
`0x80` is a valid repeat of a single byte, which is how the encoder
emits a lone high-bit literal when it is not worth an escape.  If you
are writing an encoder to round-trip against this decoder, remember
that `0x80` is not a no-op lead.

`decode` accepts `bytes`, `bytearray`, and `memoryview`, and returns
`bytes`.  Anything else raises `TypeError`.
