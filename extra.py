"""Blocks added one by one, after gen.py and compressium.py:

    python3 -I extra.py content native-sdk/src/groups.rs native-sdk/src/names.rs

- Chipped's hazard and warning stripe concretes, from a newer Chipped than gen.py reads: in the
  yellow and black concrete groups, so the chisel makes them.
- Architect's Palette's Rotten Flesh Block: nine rotten flesh, and back.

Their textures are in extra/. Running it again changes nothing.
"""
import json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
NS = "block_variety"
# id, name, the block it behaves as, the vanilla block whose group it joins, the creative tab
BLOCKS = [
    ("hazard_yellow_concrete", "Yellow Concrete (Hazard Stripes)", "minecraft:yellow_concrete", "yellow_concrete", "chipped"),
    ("warning_yellow_concrete", "Yellow Concrete (Warning Stripes)", "minecraft:yellow_concrete", "yellow_concrete", "chipped"),
    ("hazard_black_concrete", "Black Concrete (Hazard Stripes)", "minecraft:black_concrete", "black_concrete", "chipped"),
    ("rotten_flesh_block", "Rotten Flesh Block", "minecraft:nether_wart_block", None, "chipped"),
]
RECIPES = {
    "rotten_flesh_block": {"type": "minecraft:crafting_shaped", "key": {"#": "minecraft:rotten_flesh"}, "pattern": ["###"] * 3,
                           "category": "building", "result": {"id": f"{NS}:rotten_flesh_block", "count": 1}},
    "rotten_flesh_block_back": {"type": "minecraft:crafting_shapeless", "ingredients": [f"{NS}:rotten_flesh_block"],
                                "category": "misc", "result": {"id": "minecraft:rotten_flesh", "count": 9}},
}


def main(content, groups, names):
    def path(rel):
        p = os.path.join(content, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        return p

    def put(rel, obj):
        with open(path(rel), "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=1, ensure_ascii=False)

    def change(rel, edit):
        with open(path(rel), encoding="utf-8") as f:
            obj = json.load(f)
        edit(obj)
        put(rel, obj)

    def join(rel, key, iid, after=None):
        """`iid` in the list `key` of a file: after the last that starts with `after`, or at its end."""
        def edit(obj):
            items = obj[key]
            if iid not in items:
                at = max((i for i, v in enumerate(items) if after and v.startswith(after)), default=len(items) - 1)
                items.insert(at + 1, iid)
        change(rel, edit)

    rust = open(groups, encoding="utf-8").read()
    for k, name, like, group, tab in BLOCKS:
        iid = f"{NS}:{k}"
        shutil.copyfile(os.path.join(HERE, "extra", f"{k}.png"), path(f"assets/{NS}/textures/block/extra/{k}.png"))
        put(f"data/{NS}/horizon/block/{k}.json", {"template": like, "item": True})
        put(f"assets/{NS}/blockstates/{k}.json", {"variants": {"": {"model": f"{NS}:block/{k}"}}})
        put(f"assets/{NS}/models/block/{k}.json", {"parent": "minecraft:block/cube_all", "textures": {"all": f"{NS}:block/extra/{k}"}})
        put(f"assets/{NS}/models/item/{k}.json", {"parent": f"{NS}:block/{k}"})
        put(f"assets/{NS}/items/{k}.json", {"model": {"type": "minecraft:model", "model": f"{NS}:item/{k}"}})
        put(f"data/{NS}/loot_table/blocks/{k}.json", {"type": "minecraft:block", "pools": [{
            "condition": {"type": "minecraft:survives_explosion"}, "entries": [{"type": "minecraft:item", "name": iid}], "rolls": 1}],
            "random_sequence": f"{NS}:blocks/{k}"})
        change(f"assets/{NS}/lang/en_us.json", lambda lang: lang.update({f"block.{NS}.{k}": name}))
        join(f"data/{NS}/horizon/creative_tab/{tab}.json", "items", iid, f"{NS}:{group}_" if group else None)
        if not group:
            join("data/minecraft/tags/block/mineable/hoe.json", "values", iid)
            continue
        join("data/minecraft/tags/block/mineable/pickaxe.json", "values", iid)
        join("data/minecraft/tags/block/concrete.json", "values", iid)
        join("data/minecraft/tags/item/concrete.json", "values", iid)
        join(f"data/{NS}/tags/item/group/{group}.json", "values", iid)
        if f'"{iid}"' not in rust:
            rust, n = re.subn(r'(&\["minecraft:%s", [^\]]*)\]' % group, r'\1, "%s"]' % iid, rust)
            assert n == 1, group
    with open(groups, "w", encoding="utf-8", newline="\n") as f:
        f.write(rust)
    for k, recipe in RECIPES.items():
        put(f"data/{NS}/recipe/crafting/{k}.json", recipe)
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "tools", "names.py"), content, groups, names], check=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
