"""Reproduce the three Orange State diagnostics from this device."""
import struct

from PIL import Image

from build import BUILD, ROOT, build, decode, encode, entries, packets, stock_image


def pixelated(image):
    canvas = image.quantize(colors=8, method=Image.Quantize.FASTOCTREE,
                            dither=Image.Dither.NONE).convert("RGB")
    box = (0, 432, image.width, 1104)
    width, height = image.width, box[3] - box[1]
    art = image.crop(box).resize((width // 12, height // 12), Image.Resampling.BOX)
    art = art.quantize(colors=16, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    canvas.paste(art.convert("RGB").resize((width, height), Image.Resampling.NEAREST), box)
    return canvas


def fit_exactly(chunk, target):
    """Split packets without changing pixels until the stock byte length is reached."""
    extra = target - len(chunk)
    assert extra >= 0
    literal = next(k for k in range(2, 7) if (extra - 2 - 3 * k) % 5 == 0) if extra % 5 else 0
    splits = (extra - (2 + 3 * literal if literal else 0)) // 5
    out = bytearray(chunk[:12])
    for word, data in packets(chunk):
        count = word & 0x7fff
        if word & 0x8000 and count > 10:
            if literal:
                out.extend(struct.pack(">H", literal) + data * literal)
                count -= literal
                literal = 0
            pieces = min(count // 2 - 1, splits)
            out.extend((b"\x80\x02" + data) * pieces)
            splits -= pieces
            word = 0x8000 + count - 2 * pieces
        out.extend(struct.pack(">H", word) + data)
    assert len(out) == target and decode(out) == decode(chunk)
    return out


def main():
    modified = build()
    stock = stock_image()
    layout = bytearray(stock)
    for entry, original in zip(entries(modified), entries(stock), strict=True):
        pos, name, offset, size = entry
        if name not in ("orange1", "orange2"):
            continue
        with Image.open(ROOT / "assets/modified" / (name + ".png")) as image:
            chunk = encode(pixelated(image))
        assert len(chunk) <= size
        modified[offset:offset + size] = chunk.ljust(size, b"\xff")
        struct.pack_into("<I", modified, pos + 28, len(chunk))
        _, _, stock_offset, stock_size = original
        layout[stock_offset:stock_offset + stock_size] = fit_exactly(chunk, stock_size)
    for slot in "ab":
        (BUILD / f"logo_{slot}_orange_pixel.img").write_bytes(modified)
    (BUILD / "logo_b_stock_layout_orange_test.img").write_bytes(layout)

    # Literal BGR value of pixel (0, 1200) in the verified reference image.
    one_pixel = bytearray(stock)
    one_pixel[0x2EF8D8] ^= 1
    (BUILD / "logo_b_stock_one_pixel_test.img").write_bytes(one_pixel)


if __name__ == "__main__":
    main()
