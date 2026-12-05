"""Build Motorola berlin logo partitions from the stock table and editable PNGs."""
import gzip
import hashlib
import struct
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"


def entries(image):
    table_end, = struct.unpack_from("<I", image, 9)
    assert image[:9] == b"MotoLogo\0" and (table_end - 13) % 32 == 0
    for pos in range(13, table_end, 32):
        raw_name, offset, size = struct.unpack_from("<24sII", image, pos)
        assert offset % 512 == 0 and table_end <= offset < offset + size <= len(image)
        yield pos, raw_name.rstrip(b"\0").decode("ascii"), offset, size


def packets(chunk):
    assert chunk[:8] == b"MotoRun\0"
    width, height = struct.unpack_from(">HH", chunk, 8)
    offset = 12
    for _ in range(height):
        remaining = width
        while remaining:
            word, = struct.unpack_from(">H", chunk, offset)
            count = word & 0x7fff
            assert 0 < count <= remaining
            size = 3 if word & 0x8000 else 3 * count
            offset += 2
            data = chunk[offset:offset + size]
            assert len(data) == size
            yield word, data
            offset += size
            remaining -= count
    assert offset == len(chunk)


def decode(chunk):
    return b"".join(data * (word & 0x7fff) if word & 0x8000 else data
                    for word, data in packets(chunk))


def encode(image):
    width, height = image.size
    raw = image.tobytes("raw", "BGR")
    output = bytearray(b"MotoRun\0" + struct.pack(">HH", width, height))
    for y in range(height):
        row = raw[3 * width * y:3 * width * (y + 1)]
        pixels = [p for p, in struct.iter_unpack("3s", row)]
        start = literal = 0
        while start < width:
            end = start + 1
            while end < width and pixels[end] == pixels[start]:
                end += 1
            if end - start >= 2:
                if start > literal:
                    output.extend(struct.pack(">H", start - literal) + row[3 * literal:3 * start])
                output.extend(struct.pack(">H", 0x8000 + end - start) + pixels[start])
                literal = end
            start = end
        if literal < width:
            output.extend(struct.pack(">H", width - literal) + row[3 * literal:])
    return output


def stock_image():
    stock = gzip.decompress((ROOT / "stock/logo.bin.gz").read_bytes())
    assert hashlib.sha256(stock).hexdigest() == "c68fd8227dc502cf9f9cfddca67dab642b32cfb0e0157b36297ec295173505ba"
    return stock


def build():
    stock = stock_image()
    output = bytearray(stock[:1024])
    for pos, name, offset, size in entries(stock):
        chunk = stock[offset:offset + size]
        before = decode(chunk)
        with Image.open(ROOT / "assets/original" / (name + ".png")) as original:
            assert original.tobytes("raw", "BGR") == before
        with Image.open(ROOT / "assets/modified" / (name + ".png")) as modified:
            assert modified.size == struct.unpack_from(">HH", chunk, 8)
            if modified.tobytes("raw", "BGR") != before:
                chunk = encode(modified)
        output.extend(b"\xff" * (-len(output) % 512))
        struct.pack_into("<II", output, pos + 24, len(output), len(chunk))
        output.extend(chunk)
    if len(output) > len(stock):
        raise ValueError("Images exceed partition size")
    output.extend(bytes(len(stock) - len(output)))
    for _, name, offset, size in entries(output):
        with Image.open(ROOT / "assets/modified" / (name + ".png")) as modified:
            assert decode(output[offset:offset + size]) == modified.tobytes("raw", "BGR")
    BUILD.mkdir(exist_ok=True)
    for slot in "ab":
        (BUILD / f"logo_{slot}.img").write_bytes(output)
    return output


if __name__ == "__main__":
    print(hashlib.sha256(build()).hexdigest())
