"""Local scenario-container research; no installed game files are modified.

Format reference: https://github.com/33arc/WiTXtool
Sources: src/crypto.c, src/compress.c, src/main.c (read 2026-11-14).
The format uses gzip encrypted with RC4 and an MD5-derived static format key.
"""
import gzip
import hashlib
from pathlib import Path

KEY = hashlib.md5(b"W17VVI$G0ODG4M3").digest()


def crypt(data):
    state = list(range(256))
    j = 0
    for i in range(256):
        j = (j + state[i] + KEY[i % len(KEY)]) & 255
        state[i], state[j] = state[j], state[i]
    i = j = 0
    out = bytearray(len(data))
    for pos, value in enumerate(data):
        i = (i + 1) & 255
        j = (j + state[i]) & 255
        state[i], state[j] = state[j], state[i]
        out[pos] = value ^ state[(state[i] + state[j]) & 255]
    return bytes(out)


def unpack(path):
    encoded = Path(path).read_bytes()
    return unpack_bytes(encoded)


def unpack_bytes(encoded):
    """Decode one immutable snapshot, including gzip length and CRC checks."""
    compressed = crypt(encoded)
    assert compressed[:3] == b"\x1f\x8b\x08", "Not a supported scenario container"
    return gzip.decompress(compressed)


def pack(plain):
    return crypt(gzip.compress(plain, compresslevel=9, mtime=0))


if __name__ == "__main__":
    import json
    import sys
    path = Path(sys.argv[1])
    plain = unpack(path)
    result = pack(plain)
    assert gzip.decompress(crypt(result)) == plain
    dest = Path(__file__).parent / "research" / (path.stem + ".bin")
    dest.write_bytes(plain)
    print(json.dumps({"path": str(path), "plain_size": len(plain),
                      "plain_sha256": hashlib.sha256(plain).hexdigest(),
                      "container_round_trip": "identical_payload",
                      "research_payload": str(dest)}))
