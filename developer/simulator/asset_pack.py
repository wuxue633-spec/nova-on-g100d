"""Repack unmodified drawable byte ranges at build time."""
import re


def compact(pieces):
    packed = bytearray()
    offsets = {}
    for chunk in sorted(set(pieces), key=lambda data: (-len(data), data)):
        offset = packed.find(chunk)
        if offset < 0:
            overlap = min(len(chunk), len(packed))
            while overlap and not packed.endswith(chunk[:overlap]):
                overlap -= 1
            offset = len(packed) - overlap
            packed.extend(chunk[overlap:])
        offsets[chunk] = offset
    for chunk, offset in offsets.items():
        if packed[offset:offset + len(chunk)] != chunk:
            raise ValueError("Packed bitmap bytes differ")
    return bytes(packed), offsets


def glyph_stream(blob, offset, pixels):
    end = offset
    while pixels > 0:
        run = blob[end]
        end += 1
        pixels -= ((run & 127) if run & 128 else (run >> 4)) + 1
    if pixels:
        raise ValueError("Glyph runs exceed bitmap bounds")
    return blob[offset:end]


def pack_assets(source, output):
    text = source.read_text(encoding="utf8")
    array = re.search(r"const unsigned char asset_blob\[\]=\{([^}]+)\};", text)
    original = bytes(map(int, re.findall(r"\d+", array[1])))
    table = re.compile(r"((?:static const glyph F_(?!S9)\w+|const icon icons_M)\[\]=\{)([^;]+)(\};)")
    record = re.compile(r"\{(\d+)((?:,-?\d+)+)\}")
    streams = {}

    def gather(match):
        icon = match[1].startswith("const icon")
        for item in record.finditer(match[2]):
            offset = int(item[1])
            fields = list(map(int, item[2][1:].split(",")))
            if icon:
                w, h = fields
                size = ((w + 1) // 2) * h
                chunk = original[offset:offset+size]
                if len(chunk) != size:
                    raise ValueError("Truncated icon")
            else:
                _, _, w, h, _ = fields
                chunk = glyph_stream(original, offset, w*h)
            streams[(icon, offset, item[2])] = chunk

    for match in table.finditer(text):
        gather(match)
    if not streams:
        raise ValueError("No drawing tables found")
    packed, offsets = compact(streams.values())

    def relocate(match):
        icon = match[1].startswith("const icon")
        def rewrite(item):
            chunk = streams[(icon, int(item[1]), item[2])]
            return "{" + str(offsets[chunk]) + item[2] + "}"
        return match[1] + record.sub(rewrite, match[2]) + match[3]

    text = table.sub(relocate, text)
    text = re.sub(r"(const unsigned char asset_blob\[\]=\{)[^}]+(\};)",
                  lambda m: m[1] + ",".join(map(str, packed)) + m[2], text, count=1)
    output.write_text(text, encoding="utf8")
    print(f"Upstream bitmap pool: {len(original)} -> {len(packed)} B, {len(streams)} references checked")
