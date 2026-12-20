"""Fastest run-length encoder (pure Python, standard library only).

Reads the single file in /input and writes the encoding to the matching
file in /output: every maximal run of one lowercase letter becomes that
letter followed by the run length in decimal (aaabbc -> a3b2c1).

Measured choices (900k-letter lines, this machine):
- No `re` import: importing it costs more per process than it saves.
- A short sample of the line decides between two loop shapes. When most
  runs are a single letter, extending the output with a precomputed
  two-byte pair (b"a1" .. b"z1") wins; when runs are longer, appending
  the letter and extending with a precomputed count wins.
- Counts up to 999 are precomputed bytes; longer counts fall back to
  str(n).encode(), which only long-run lines ever reach.
- Revision note: the sample window stays at 8KB; a wider sample made
  the choice itself cost more than the loop it was choosing between.
"""

import os

_COUNTS = [str(i).encode() for i in range(1000)]
_PAIRS = [bytes((c,)) + b"1" for c in range(256)]


def _encode_singles(data: bytes) -> bytes:
    """Loop shape for lines dominated by runs of length one."""
    out = bytearray()
    extend = out.extend
    pairs = _PAIRS
    counts = _COUNTS
    prev = data[0]
    n = 1
    for c in data[1:]:
        if c == prev:
            n += 1
        else:
            if n == 1:
                extend(pairs[prev])
            elif n < 1000:
                extend(bytes((prev,)) + counts[n])
            else:
                extend(bytes((prev,)) + str(n).encode())
            prev = c
            n = 1
    if n == 1:
        extend(pairs[prev])
    elif n < 1000:
        extend(bytes((prev,)) + counts[n])
    else:
        extend(bytes((prev,)) + str(n).encode())
    return bytes(out)


def _encode_runs(data: bytes) -> bytes:
    """Loop shape for lines with many runs longer than one letter."""
    out = bytearray()
    append = out.append
    extend = out.extend
    counts = _COUNTS
    prev = data[0]
    n = 1
    for c in data[1:]:
        if c == prev:
            n += 1
        else:
            append(prev)
            extend(counts[n] if n < 1000 else str(n).encode())
            prev = c
            n = 1
    append(prev)
    extend(counts[n] if n < 1000 else str(n).encode())
    return bytes(out)


def encode(data: bytes) -> bytes:
    if not data:
        return b""
    # Sample the first bytes: if over 60% of complete runs there are a
    # single letter, the pair-extend loop measured faster.
    sample = data[:8192]
    runs = 0
    singles = 0
    run_len = 1
    prev = sample[0]
    for c in sample[1:]:
        if c == prev:
            run_len += 1
        else:
            runs += 1
            if run_len == 1:
                singles += 1
            prev = c
            run_len = 1
    if runs and singles * 5 > runs * 3:
        return _encode_singles(data)
    return _encode_runs(data)


def main() -> None:
    name = os.listdir("/input")[0]
    with open("/input/" + name, "rb") as fh:
        data = fh.read().strip()
    os.makedirs("/output", exist_ok=True)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open("/output/" + out_name, "wb") as fh:
        fh.write(encode(data) + b"\n")


if __name__ == "__main__":
    main()
