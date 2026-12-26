"""Compressed blocks for Block Variety, after Compressium's list (its art is All Rights Reserved and
is not used): each block 1x to 9x, nine of one level crafted into one of the next and back.

Textures are made here: the block's Programmer Art texture (Programmer Art Continuation for netherite,
copper and cobbled deepslate) (from BASE, a folder of 16x16 PNGs named
as below; not kept in git), darker each level, with a frame and up to 8 gold pips plus a centre mark
at 9x, all drawn by this script. Run after gen.py:  python3 compressium.py BASE content [LAYERS]

With LAYERS, a folder of Compressium's layer_1.png to layer_9.png (its black borders, growing each
level), those are laid over the base instead. They are Compressium's art (All Rights Reserved):
for a local build only, never a public one without its author's permission.
"""
import json, os, struct, sys, zlib

# (our name, the block it compresses, its texture file in BASE)
BLOCKS = [
    ("cobblestone", "minecraft:cobblestone", "cobblestone"),
    ("stone", "minecraft:stone", "stone"),
    ("dirt", "minecraft:dirt", "dirt"),
    ("sand", "minecraft:sand", "sand"),
    ("red_sand", "minecraft:red_sand", "red_sand"),
    ("gravel", "minecraft:gravel", "gravel"),
    ("netherrack", "minecraft:netherrack", "netherrack"),
    ("soul_sand", "minecraft:soul_sand", "soul_sand"),
    ("end_stone", "minecraft:end_stone", "end_stone"),
    ("andesite", "minecraft:andesite", "andesite"),
    ("diorite", "minecraft:diorite", "diorite"),
    ("granite", "minecraft:granite", "granite"),
    ("cobbled_deepslate", "minecraft:cobbled_deepslate", "cobbled_deepslate"),
    ("oak_planks", "minecraft:oak_planks", "oak_planks"),
    ("snow", "minecraft:snow_block", "snow"),
    ("clay", "minecraft:clay", "clay"),
    ("obsidian", "minecraft:obsidian", "obsidian"),
    ("coal", "minecraft:coal_block", "coal_block"),
    ("iron", "minecraft:iron_block", "iron_block"),
    ("copper", "minecraft:copper_block", "copper_block"),
    ("gold", "minecraft:gold_block", "gold_block"),
    ("redstone", "minecraft:redstone_block", "redstone_block"),
    ("lapis", "minecraft:lapis_block", "lapis_block"),
    ("diamond", "minecraft:diamond_block", "diamond_block"),
    ("emerald", "minecraft:emerald_block", "emerald_block"),
    ("quartz", "minecraft:quartz_block", "quartz_block_side"),
    ("netherite", "minecraft:netherite_block", "netherite_block"),
]
LEVELS = 9
NS = "block_variety"


def png_read(path):
    b = open(path, "rb").read()
    i, idat, pal, trns = 8, b"", None, None
    while i < len(b):
        n, = struct.unpack(">I", b[i:i + 4]); t = b[i + 4:i + 8]; d = b[i + 8:i + 8 + n]; i += 12 + n
        if t == b"IHDR": w, h, bd, ct, _, _, il = struct.unpack(">IIBBBBB", d)
        elif t == b"PLTE": pal = [tuple(d[k:k + 3]) for k in range(0, len(d), 3)]
        elif t == b"tRNS": trns = d
        elif t == b"IDAT": idat += d
    assert il == 0 and (bd == 8 or ct in (0, 3)), (path, bd, il)
    ch = {6: 4, 2: 3, 3: 1, 4: 2, 0: 1}[ct]
    st = w * ch if bd == 8 else (w * bd + 7) // 8
    raw = zlib.decompress(idat); out = []; prev = bytearray(st); p = 0; bpp = max(1, ch if bd == 8 else 1)
    for _ in range(h):
        f = raw[p]; line = bytearray(raw[p + 1:p + 1 + st]); p += 1 + st
        for x in range(st):
            a = line[x - bpp] if x >= bpp else 0; c = prev[x - bpp] if x >= bpp else 0; u = prev[x]
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + u) & 255
            elif f == 3: line[x] = (line[x] + (a + u) // 2) & 255
            elif f == 4:
                pp = a + u - c; pa, pb, pc = abs(pp - a), abs(pp - u), abs(pp - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else u if pb <= pc else c)) & 255
        prev = line; row = []
        for x in range(w):
            if bd < 8:
                k = (line[(x * bd) // 8] >> (8 - bd - (x * bd) % 8)) & ((1 << bd) - 1)
                row.append(pal[k] + ((trns[k] if trns and k < len(trns) else 255),) if ct == 3 else (k * 255 // ((1 << bd) - 1),) * 3 + (255,))
                continue
            px = line[x * ch:(x + 1) * ch]
            if ct == 6: row.append(tuple(px))
            elif ct == 2: row.append(tuple(px) + (255,))
            elif ct == 3: row.append(pal[px[0]] + ((trns[px[0]] if trns and px[0] < len(trns) else 255),))
            elif ct == 4: row.append((px[0],) * 3 + (px[1],))
            else: row.append((px[0],) * 3 + (255,))
        out.append(row)
    return [r[:w] for r in out[:w]]  # an animated strip: its first frame


def png_write(path, px):
    h, w = len(px), len(px[0])
    raw = b"".join(b"\x00" + bytes(c for p in r for c in p) for r in px)
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 9)) + ch(b"IEND", b""))


def mix(a, b, t):
    return tuple(round(a[i] * (1 - t) + b[i] * t) for i in range(3)) + (255,)


PIPS = [(2, 2), (13, 2), (2, 13), (13, 13), (7, 2), (2, 7), (13, 7), (7, 13)]


def compressed(base, n):
    size = len(base)
    s = size / 16
    px = [[(round(p[0] * (1 - 0.06 * n)), round(p[1] * (1 - 0.06 * n)), round(p[2] * (1 - 0.06 * n)), 255) for p in row] for row in base]
    edge = (24, 22, 30)
    for y in range(size):
        for x in range(size):
            if min(x, y, size - 1 - x, size - 1 - y) < s:
                px[y][x] = mix(px[y][x], edge, 0.45 + 0.05 * n)
    gold = (236, 200, 84)
    marks = PIPS[:min(n, 8)] + ([(7, 7), (8, 7), (7, 8), (8, 8)] if n == 9 else [])
    for (mx, my) in marks:
        for yy in range(int(my * s), int((my + 1) * s)):
            for xx in range(int(mx * s), int((mx + 1) * s)):
                px[yy][xx] = mix(px[yy][xx], gold, 0.8)
    return px


def layered(base, layer):
    size = len(layer)
    out = []
    for y in range(size):
        row = []
        for x in range(size):
            b = base[y * len(base) // size][x * len(base) // size]
            o = layer[y][x]
            a = o[3] / 255
            row.append(tuple(round(b[i] * (1 - a) + o[i] * a) for i in range(3)) + (255,))
        out.append(row)
    return out


def title(name):
    return " ".join(w.capitalize() for w in name.split("_"))


def main(base_dir, content, layers_dir=None):
    layers = [png_read(os.path.join(layers_dir, f"layer_{n}.png")) for n in range(1, LEVELS + 1)] if layers_dir else None
    def put(rel, obj):
        p = os.path.join(content, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump(obj, open(p, "w"), indent=1)
    lang_path = os.path.join(content, "assets", NS, "lang", "en_us.json")
    lang = json.load(open(lang_path, encoding="utf-8"))
    tab = []
    for name, block, tex in BLOCKS:
        base = png_read(os.path.join(base_dir, tex + ".png"))
        for n in range(1, LEVELS + 1):
            k = f"compressed_{name}_{n}"
            iid = f"{NS}:{k}"
            tab.append(iid)
            tp = os.path.join(content, "assets", NS, "textures", "block", "compressed", f"{name}_{n}.png")
            os.makedirs(os.path.dirname(tp), exist_ok=True)
            png_write(tp, layered(base, layers[n - 1]) if layers else compressed(base, n))
            put(f"data/{NS}/horizon/block/{k}.json", {"template": block, "item": True})
            put(f"assets/{NS}/blockstates/{k}.json", {"variants": {"": {"model": f"{NS}:block/{k}"}}})
            put(f"assets/{NS}/models/block/{k}.json", {"parent": "minecraft:block/cube_all", "textures": {"all": f"{NS}:block/compressed/{name}_{n}"}})
            put(f"assets/{NS}/models/item/{k}.json", {"parent": f"{NS}:block/{k}"})
            put(f"assets/{NS}/items/{k}.json", {"model": {"type": "minecraft:model", "model": f"{NS}:item/{k}"}})
            put(f"data/{NS}/loot_table/blocks/{k}.json", {"type": "minecraft:block", "pools": [{"condition": {"type": "minecraft:survives_explosion"}, "entries": [{"type": "minecraft:item", "name": iid}], "rolls": 1}], "random_sequence": f"{NS}:blocks/{k}"})
            below = block if n == 1 else f"{NS}:compressed_{name}_{n - 1}"
            put(f"data/{NS}/recipe/crafting/{k}.json", {"type": "minecraft:crafting_shaped", "key": {"#": below}, "pattern": ["###", "###", "###"], "category": "building", "result": {"id": iid, "count": 1}})
            put(f"data/{NS}/recipe/crafting/{k}_back.json", {"type": "minecraft:crafting_shapeless", "ingredients": [iid], "category": "building", "result": {"id": below, "count": 9}})
            lang[f"block.{NS}.{k}"] = f"Compressed {title(name)} {n}x"
    put(f"data/{NS}/horizon/creative_tab/compressed.json", {"title": f"itemGroup.{NS}.compressed", "icon": f"{NS}:compressed_cobblestone_1", "items": tab})
    lang[f"itemGroup.{NS}.compressed"] = "Block Variety: Compressed"
    json.dump(lang, open(lang_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(len(tab), "compressed blocks")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
