"""Decoder for the run-length encoding fork used by BinHex 5.0.

The BinHex 5.0 RLE stream is a byte-oriented format.  Each run is
introduced by a single lead byte.  The high bit of the lead byte selects
between the two run kinds:

* ``0x00`` lead byte: the next byte is emitted literally.  This is the
escape used to emit a byte whose value happens to look like a run lead.
* ``0x80 | (n - 1)`` lead byte: the following byte is repeated ``n``
  times, where ``n`` is in ``1..128``.  A lead of ``0x80`` therefore
  means "repeat once" (a literal byte with the high bit set), and a lead
  of ``0xFF`` means "repeat 128 times".

Any other byte (that is, a byte in ``0x01..0x7F``) is emitted as-is.
This matches the way the BinHex 5.0 encoder writes runs: it only ever
introduces a lead byte for a repeat or for an escaped literal, and it
leaves ordinary low bytes untouched so that non-repeating data stays
readable in a hex dump.

The decoder is deliberately strict about truncated input.  A run that
promises a payload byte but reaches end-of-input raises
:class:`RLEError` rather than silently returning a short buffer, because
silent truncation hides corruption in an archive that is otherwise
checksummed.
"""

from __future__ import annotations

__all__ = ["RLEError", "decode"]


class RLEError(ValueError):
    """Raised when an RLE stream is malformed or truncated."""


# The literal-escape lead byte.  Kept as a named constant so the decoder
# and any future encoder cannot drift apart on the magic value.
_ESCAPE = 0x00

# A repeat lead byte is any byte with the high bit set.  The low seven
# bits encode ``count - 1`` so that a lead of 0x80 is a valid one-byte
# repeat (needed for high-bit literals that follow a repeat lead).
_REPEAT_MASK = 0x80
_REPEAT_COUNT_MASK = 0x7F


def decode(data: bytes) -> bytes:
    """Decode a BinHex 5.0 RLE byte stream.

    ``data`` is the raw RLE fork.  The return value is the decoded
    payload.  ``bytes`` is accepted for any bytes-like object because
    the BinHex reader already has the fork in memory as a ``bytes``
    slice; accepting ``bytearray`` and ``memoryview`` as well keeps the
    call site from having to copy.

    Raises :class:`RLEError` if the stream ends in the middle of a run.
    """

    # ``bytes`` is the common case and avoids a copy; ``bytearray`` and
    # ``memoryview`` are normalised here so the loop below only has to
    # deal with integer indexing.
    if isinstance(data, (bytearray, memoryview)):
        data = bytes(data)
    elif not isinstance(data, bytes):
        raise TypeError("decode() expects a bytes-like object")

    out = bytearray()
    i = 0
    n = len(data)

    while i < n:
        lead = data[i]
        i += 1

        if lead == _ESCAPE:
            # Literal escape: the next byte is copied verbatim.  A
            # truncated escape is an error, not a zero byte.
            if i >= n:
                raise RLEError(
                    "truncated literal escape at offset %d" % (i - 1)
                )
            out.append(data[i])
            i += 1
        elif lead & _REPEAT_MASK:
            count = (lead & _REPEAT_COUNT_MASK) + 1
            if i >= n:
                raise RLEError(
                    "truncated repeat run at offset %d" % (i - 1)
                )
            out.extend(bytes([data[i]]) * count)
            i += 1
        else:
            # Ordinary low byte: emit unchanged.  This is the fast path
            # for non-repeating data.
            out.append(lead)

    return bytes(out)
