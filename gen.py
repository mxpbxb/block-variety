#!/usr/bin/env python3
"""Builds the Horizon content mod `block_variety` (Block Variety): every block of Chipped and Chisel,
and Block Carpentry's frames, in one mod.

    python3 -I gen.py <unpacked chipped jar> <unpacked Chisel jar> <vanilla 26.3 data dir> <out dir> <unpacked Block Carpentry jar>

Everything is written under the namespace `chipped` first and moved to `block_variety` at the end.

Chipped (1.16, by Terrarium) gives its blocks as `chipped:<base>_<n>`, kept as they are. Chisel
(1.12.2, by the Chisel team) gives each block's variants in one forge blockstate; each variant
becomes `chipped:chisel_<block>_<variant>` (Horizon declares a mod's blocks in its own namespace).
Chisel's layered models (an overlay on a base) are flattened into one texture each, and its
connected textures drawn as their plain tile. There are no Chipped workbenches: the chisel (the
native part `block_variety_native`) turns a group's blocks into one another. A group is a vanilla block's
family (the vanilla block first), or a Chisel block of its own with no vanilla block.

Each block copies its vanilla template's behaviour, loot (dropping itself where the template
drops itself) and tags (mining tool, tool level, and the rest).
"""
import hashlib, json, os, re, shutil, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools'))
import png  # noqa: E402
import blackstone  # noqa: E402
import cull  # noqa: E402
import families  # noqa: E402
# Chipped's blackstone (and gilded blackstone), darkened into Programmer Art Continuation's.
BLACKSTONE = re.compile(r'(gilded_)?blackstone_\d+$')
# Chipped's basalt, brought onto the pack's basalt the same way.
BASALT = re.compile(r'basalt_\d+$')

CHIPPED, CHISEL, VANILLA, OUT = sys.argv[1:5]
# Chipped 1.18.2's jar, and its textures recoloured to Programmer Art Continuation (`jars/pa1182`):
# its blocks of vanilla blocks that Chipped 1.18.1 gave nothing to.
CHIPPED2 = sys.argv[7] if len(sys.argv) > 7 else None
PA2 = sys.argv[8] if len(sys.argv) > 8 else None
# Chipped 1.18.1's textures of the families whose Programmer Art Continuation recolour is harsh
# (`jars/pa1181`, by the same Recolor.java): used in place of the 1.18.1 jar's.
PA1 = sys.argv[9] if len(sys.argv) > 9 else None
# Those families also take in Chipped 1.18.2's blocks of theirs (recoloured, from `jars/pa1182`), though
# Chipped 1.18.1 has blocks of them: numbered on from 1.18.1's last, their models and textures under
# `pa1182/`. A 1.18.2 block whose textures are all ones 1.18.1 already has is left out.
HARSH = {'andesite', 'granite', 'netherrack', 'obsidian'}
VERSION = "0.5.6"
DIRS = ['down', 'up', 'north', 'south', 'west', 'east']
COLORS = {'black': 'black', 'blue': 'blue', 'brown': 'brown', 'cyan': 'cyan', 'gray': 'gray', 'green': 'green',
          'lightblue': 'light_blue', 'light_blue': 'light_blue', 'lightgray': 'light_gray', 'light_gray': 'light_gray',
          'silver': 'light_gray', 'lime': 'lime', 'magenta': 'magenta', 'orange': 'orange', 'pink': 'pink',
          'purple': 'purple', 'red': 'red', 'white': 'white', 'yellow': 'yellow'}
# Chipped's crafting stations: left out (the chisel does their work).
WORKBENCHES = {'alchemy_bench', 'botanist_workbench', 'carpenters_table', 'glassblower', 'loom_table',
               'mason_table', 'mechanist_workbench'}
# Blocks that have no item (placed only by their standing form), and that form's item.
WALL = {'minecraft:wall_torch': 'minecraft:torch', 'minecraft:redstone_wall_torch': 'minecraft:redstone_torch'}

if os.path.isdir(OUT):
    for sub in ('assets', 'data'):
        shutil.rmtree(os.path.join(OUT, sub), ignore_errors=True)
os.makedirs(OUT, exist_ok=True)


def wjson(rel, obj):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', newline='\n') as f:
        json.dump(obj, f, indent=1)
        f.write('\n')


def copy(src, rel):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    shutil.copyfile(src, p)


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


# ---- Vanilla: which blocks exist, their loot and their tags -----------------------------------
VLOOT = os.path.join(VANILLA, 'data/minecraft/loot_table/blocks')
def exists(block):
    return block in WALL or os.path.exists(os.path.join(VLOOT, block.split(':')[1] + '.json'))

def read_tags(kind):
    root = os.path.join(VANILLA, 'data/minecraft/tags', kind)
    by_member = {}
    for r, _, fs in os.walk(root):
        for f in fs:
            if f.endswith('.json'):
                tag = os.path.relpath(os.path.join(r, f), root)[:-5].replace(os.sep, '/')
                for v in load(os.path.join(r, f)).get('values', []):
                    v = v if isinstance(v, str) else v.get('id', '')
                    if not v.startswith('#'):
                        by_member.setdefault(v if ':' in v else 'minecraft:' + v, []).append(tag)
    return by_member
BLOCK_TAGS, ITEM_TAGS = read_tags('block'), read_tags('item')

lang, tabs, report = {}, {'chipped': [], 'chisel': []}, {'blocks': 0, 'left_out': {}}
out_tags = {'block': {}, 'item': {}}
groups, group_order, itemless = {}, [], []


def left_out(why, what):
    report['left_out'].setdefault(why, []).append(what)


def swap(obj, new):
    if isinstance(obj, dict):
        return {k: swap(v, new) for k, v in obj.items()}
    if isinstance(obj, list):
        return [swap(v, new) for v in obj]
    return new.get(obj, obj) if isinstance(obj, str) else obj


def block(bid, template, group, name, tab, item=True, standing=None):
    """One block's Horizon declaration, loot, tags, name, tab place and group."""
    full = 'chipped:' + bid
    wjson('data/chipped/horizon/block/%s.json' % bid, {'template': template, 'item': item})
    # Loot: the template's, with the template (and its item) swapped for this block's item.
    src_t = WALL.get(template, template)
    drop = full if item else standing
    loot_file = os.path.join(VLOOT, src_t.split(':')[1] + '.json')
    if os.path.exists(loot_file):
        # Stone's table gives cobblestone without silk touch; a block made on stone's template drops itself.
        extra = {'minecraft:cobblestone': drop} if src_t == 'minecraft:stone' else {}
        loot = swap(load(loot_file), {template: drop, src_t: drop, **extra})
        loot['random_sequence'] = 'chipped:blocks/' + bid
        wjson('data/chipped/loot_table/blocks/%s.json' % bid, loot)
    for tag in BLOCK_TAGS.get(template, []):
        out_tags['block'].setdefault(tag, []).append(full)
    if item:
        for tag in ITEM_TAGS.get(template, []):
            out_tags['item'].setdefault(tag, []).append(full)
        tabs[tab].append(full)
    else:
        itemless.append(full)
    lang['block.chipped.' + bid] = name
    if group not in groups:
        groups[group] = [group] if group.startswith('minecraft:') else []
        group_order.append(group)
    groups[group].append(full)
    report['blocks'] += 1


def item_model(bid, model_ref):
    wjson('assets/chipped/items/%s.json' % bid, {'model': {'type': 'minecraft:model', 'model': model_ref}})


# ---- Chipped: kept as it is, its models and textures copied -----------------------------------
CA = os.path.join(CHIPPED, 'assets/chipped')
copied = set()
# The groups Chipped 1.18.1 gave blocks to: Chipped 1.18.2 adds nothing to them (but HARSH's).
chipped_groups = set()
PA1A = os.path.join(PA1, 'assets/chipped') if PA1 else None
# Each base's last 1.18.1 number (1.18.2's blocks of a HARSH base are numbered on from it).
last_1181 = {}

def renamed(ref, prefix):
    """`chipped:a/b` as `chipped:<prefix>a/b` (other namespaces as they are)."""
    return 'chipped:' + prefix + ref.split(':', 1)[1] if prefix and ref.startswith('chipped:') else ref


def copy_chipped_model(ref, ca=None, pa=None, prefix=''):
    """A chipped model, its chipped parents and its chipped textures (from the jar's assets `ca`, a
    texture from the recoloured assets `pa` instead where it has one), each written under `prefix`."""
    ca = ca or CA
    if not ref.startswith('chipped:') or renamed(ref, prefix) in copied:
        return
    copied.add(renamed(ref, prefix))
    path = ref.split(':', 1)[1]
    src = os.path.join(ca, 'models', path + '.json')
    if not os.path.isfile(src):
        raise FileNotFoundError(src)
    m = load(src)
    out_m = dict(m)
    if prefix:
        if 'parent' in out_m:
            out_m['parent'] = renamed(out_m['parent'], prefix)
        if 'textures' in out_m:
            out_m['textures'] = {k: renamed(v, prefix) if not v.startswith('#') else v for k, v in out_m['textures'].items()}
    wjson('assets/chipped/models/%s%s.json' % (prefix, path), out_m)
    if 'parent' in m:
        copy_chipped_model(m['parent'], ca, pa, prefix)
    for tex in m.get('textures', {}).values():
        if tex.startswith('chipped:'):
            tp = tex.split(':', 1)[1]
            for ext in ('.png', '.png.mcmeta'):
                s = os.path.join(ca, 'textures', tp + ext)
                if pa and os.path.exists(os.path.join(pa, 'textures', tp + ext)):
                    s = os.path.join(pa, 'textures', tp + ext)
                if os.path.exists(s):
                    copy(s, 'assets/chipped/textures/%s%s%s' % (prefix, tp, ext))
                    if ext == '.png' and BLACKSTONE.match(tp.split('/')[-1]):
                        out = os.path.join(OUT, 'assets/chipped/textures', prefix + tp + ext)
                        png.write(out, blackstone.darken(png.read(out)))
                    elif ext == '.png' and BASALT.match(tp.split('/')[-1]):
                        out = os.path.join(OUT, 'assets/chipped/textures', prefix + tp + ext)
                        png.write(out, blackstone.basalt(png.read(out)))
                    elif ext == '.png' and cull.DESHINE.fullmatch(tp.split('/')[-1]):
                        out = os.path.join(OUT, 'assets/chipped/textures', prefix + tp + ext)
                        im = cull.deshine(png.read(out))
                        png.write(out, cull.nails(im) if cull.NAILS.fullmatch(tp.split('/')[-1]) else im)

def chipped_missing(state, ca, pa, extra=()):
    """The first model or texture a 1.18.2 block's blockstate needs that neither jar has (Chipped
    1.18.2 shipped logs 12 to 22 with models but no textures), else None."""
    seen = set()
    todo = list(models_in(state)) + list(extra)
    while todo:
        ref = todo.pop()
        if not ref.startswith('chipped:') or ref in seen:
            continue
        seen.add(ref)
        path = ref.split(':', 1)[1]
        src = os.path.join(ca, 'models', path + '.json')
        if not os.path.isfile(src):
            return 'model ' + path
        m = load(src)
        if 'parent' in m:
            todo.append(m['parent'])
        for tex in m.get('textures', {}).values():
            if tex.startswith('chipped:'):
                tp = tex.split(':', 1)[1] + '.png'
                if not os.path.exists(os.path.join(ca, 'textures', tp)) and not (pa and os.path.exists(os.path.join(pa, 'textures', tp))):
                    return 'texture ' + tp
    return None

OLD_DOOR = {'minecraft:block/door_bottom', 'minecraft:block/door_bottom_rh', 'minecraft:block/door_top', 'minecraft:block/door_top_rh'}

def modern_door(state):
    """Chipped 1.18.2's doors use 1.18's door parents (door_bottom, door_bottom_rh, ...), which 26.3
    no longer has: give each door the eight models of 26.3's doors (door_<half>_<hinge>[_open]) and
    point its blockstate at them, keeping the rotations (26.3's are the same)."""
    variants = state.get('variants', {})
    old = set()
    for key, v in variants.items():
        ref = v.get('model', '')
        path = ref.split(':', 1)[1] if ':' in ref else ref
        src = os.path.join(OUT, 'assets/chipped/models', path + '.json')
        if not ref.startswith('chipped:') or not os.path.isfile(src):
            return
        m = load(src)
        if m.get('parent') not in OLD_DOOR:
            return
        p = dict(kv.split('=') for kv in key.split(','))
        half = 'bottom' if p['half'] == 'lower' else 'top'
        name = '%s_%s%s' % (half, p['hinge'], '_open' if p['open'] == 'true' else '')
        d = os.path.dirname(path)
        stem = re.sub(r'_(bottom|top)(_hinge)?$', '', os.path.basename(path))
        new = '%s/%s_%s' % (d, stem, name) if d else '%s_%s' % (stem, name)
        wjson('assets/chipped/models/%s.json' % new, {'parent': 'minecraft:block/door_' + name, 'textures': m['textures']})
        v['model'] = 'chipped:' + new
        old.add(src)
    for src in old:
        if os.path.exists(src):
            os.remove(src)

def models_in(state):
    found = []
    def walk(o):
        if isinstance(o, dict):
            if isinstance(o.get('model'), str):
                found.append(o['model'])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(state)
    return found

def chipped_family(base):
    """(template, group) of a Chipped base."""
    m = re.fullmatch(r'(.+)_wood_glass(_pane)?', base)
    if m:
        return ('minecraft:glass_pane' if m.group(2) else 'minecraft:glass'), 'chipped:' + base
    special = {'special_lantern': 'minecraft:lantern', 'special_soul_lantern': 'minecraft:soul_lantern'}
    if base in special:
        return special[base], special[base]
    m = re.fullmatch(r'(pumpkin|carved_pumpkin|jack_o_lantern)_(end2?|nether)', base)
    if m:
        return 'minecraft:' + m.group(1), 'minecraft:' + m.group(1)
    return 'minecraft:' + base, 'minecraft:' + base

for f in sorted(os.listdir(os.path.join(CA, 'blockstates')), key=lambda f: [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', f)]):
    bid = f[:-5]
    m = re.fullmatch(r'(.+)_(\d+)', bid)
    base, n = (m.group(1), m.group(2)) if m else (bid, None)
    if bid in WORKBENCHES:
        continue
    if bid in cull.CUT:
        left_out('chipped: cut', '%s (%s)' % (bid, cull.CUT[bid]))
        continue
    template, group = chipped_family(base)
    if not exists(template):
        left_out('chipped: no vanilla template', bid)
        continue
    state = load(os.path.join(CA, 'blockstates', f))
    im = os.path.join(CA, 'models/item', bid + '.json')
    try:
        for ref in models_in(state):
            copy_chipped_model(ref, CA, PA1A)
        if os.path.exists(im):
            copy_chipped_model('chipped:item/' + bid, CA, PA1A)
    except FileNotFoundError as e:
        left_out('chipped: missing model', '%s (%s)' % (bid, os.path.basename(str(e))))
        continue
    wjson('assets/chipped/blockstates/%s.json' % bid, state)
    item = template not in WALL
    if item:
        item_model(bid, 'chipped:item/' + bid if os.path.exists(im) else models_in(state)[0])
    title = base.replace('_', ' ').title()
    standing = None if item else 'chipped:' + bid.replace('wall_torch', 'torch')
    block(bid, template, group, '%s (Chipped %s)' % (title, n) if n else title, 'chipped', item, standing)
    chipped_groups.add(group)
    if n:
        last_1181[base] = max(last_1181.get(base, 0), int(n))

# ---- Chisel: each forge blockstate variant flattened into a plain model -----------------------
XA = os.path.join(CHISEL, 'assets/chisel')
# Its textures by lowercase path: its blockstates' case doesn't always match its files'.
TEXFILES = {}
for r, _, fs in os.walk(os.path.join(XA, 'textures')):
    for f in fs:
        if f.endswith('.png'):
            rel = os.path.relpath(os.path.join(r, f), os.path.join(XA, 'textures'))[:-4].replace(os.sep, '/')
            TEXFILES[rel.lower()] = os.path.join(r, f)

def tex_file(tex):
    """A Chisel texture's png, or None. `extra/` ones are sometimes at the block's top level."""
    path = tex.split(':', 1)[1].lower()
    return TEXFILES.get(path) or TEXFILES.get(path.replace('/extra/', '/'))

names = {}
for line in open(os.path.join(XA, 'lang/en_us.lang'), encoding='utf-8', errors='replace'):
    if '=' in line:
        k, v = line.rstrip('\n').split('=', 1)
        names[k] = v.strip()

# 1.12 vanilla texture names, where a Chisel variant draws one (only on its own, never layered).
V112 = {'stone_slab_top': 'smooth_stone', 'stone_slab_side': 'smooth_stone_slab_side', 'brick': 'bricks',
        'nether_brick': 'nether_bricks', 'hardened_clay': 'terracotta', 'prismarine_rough': 'prismarine',
        'sandstone_normal': 'sandstone', 'red_sandstone_normal': 'red_sandstone', 'stonebrick': 'stone_bricks',
        'quartz_block_lines_top': 'quartz_pillar_top', 'quartz_block_lines': 'quartz_pillar', 'end_bricks': 'end_stone_bricks'}
for w, m in [('oak', 'oak'), ('spruce', 'spruce'), ('birch', 'birch'), ('jungle', 'jungle'), ('acacia', 'acacia'), ('big_oak', 'dark_oak')]:
    V112['planks_' + w] = m + '_planks'
    V112['log_' + w] = m + '_log'
    V112['log_%s_top' % w] = m + '_log_top'
MODERN_SAME = {'stone', 'cobblestone', 'obsidian', 'glass', 'glowstone', 'netherrack', 'end_stone', 'dirt', 'ice',
               'iron_block', 'gold_block', 'diamond_block', 'emerald_block', 'lapis_block', 'redstone_block',
               'coal_block', 'quartz_block_top', 'quartz_block_side', 'quartz_block_bottom', 'sandstone_top',
               'sandstone_bottom', 'red_sandstone_top', 'red_sandstone_bottom', 'purpur_block', 'packed_ice',
               'lava_still', 'water_still', 'mossy_cobblestone', 'bookshelf', 'iron_bars'}

def vanilla_tex(tex):
    path = tex.split(':', 1)[-1]
    if not path.startswith('blocks/'):
        return None
    name = path[len('blocks/'):]
    m = re.fullmatch(r'glass_pane_top(?:_(\w+))?', name)
    if m:
        c = m.group(1)
        if c and c not in COLORS:
            return None
        return 'minecraft:block/' + ('%s_stained_glass_pane_top' % COLORS[c] if c else 'glass_pane_top')
    name = V112.get(name, name if name in MODERN_SAME else None)
    return 'minecraft:block/' + name if name else None

BUILTIN = {
    'block/cube_all': {d: ['#all'] for d in DIRS},
    'block/cube_column': {'up': ['#end'], 'down': ['#end'], **{d: ['#side'] for d in DIRS[2:]}},
    'block/cube_bottom_top': {'up': ['#top'], 'down': ['#bottom'], **{d: ['#side'] for d in DIRS[2:]}},
    'block/cube': {d: ['#' + d] for d in DIRS},
    'block/block': {}, 'block/block_no_ao': {},
}

def model_ref(ref, from_state):
    ns, path = ref.split(':', 1) if ':' in ref else ('minecraft', ref)
    if from_state and not path.startswith('block/'):
        path = 'block/' + path
    return ns, path

def flatten(ref, from_state=True, depth=0):
    """(textures, faces): faces maps each direction to its layers (texture refs, bottom first,
    each with whether it is tinted); None for a model that is not a full cube."""
    ns, path = model_ref(ref, from_state)
    if ns == 'minecraft' and path in BUILTIN:
        return {}, {d: [(t, False) for t in BUILTIN[path].get(d, [])] for d in DIRS}
    if ns != 'chisel' or depth > 8:
        return None
    p = os.path.join(XA, 'models', path + '.json')
    if not os.path.exists(p):
        return None
    m = load(p)
    textures, faces = {}, {d: [] for d in DIRS}
    if 'parent' in m:
        got = flatten(m['parent'], False, depth + 1)
        if got is None:
            return None
        textures, faces = got
    textures = {**textures, **m.get('textures', {})}
    if 'elements' in m:
        faces = {d: [] for d in DIRS}
        for el in m['elements']:
            full = all(abs(a - b) <= 0.11 for a, b in zip(el['from'] + el['to'], [0, 0, 0, 16, 16, 16]))
            if not full:
                return None
            for d, face in el.get('faces', {}).items():
                if 'uv' in face and face['uv'] != [0, 0, 16, 16]:
                    return None
                faces[d].append((face['texture'], 'tintindex' in face))
    return textures, faces

def resolve(tex, textures, seen=0):
    while tex.startswith('#') and seen < 10:
        tex = textures.get(tex[1:], '')
        seen += 1
    return tex if tex and not tex.startswith('#') else None

made = {}
def chisel_png(tex):
    """A Chisel texture copied in (with its animation only); its new id, or None."""
    if tex in made:
        return made[tex]
    made[tex] = None
    src = tex_file(tex)
    if src is None:
        return None
    rel = os.path.relpath(src, os.path.join(XA, 'textures'))[:-4].replace(os.sep, '/')
    to = 'block/chisel/' + re.sub(r'[^a-z0-9_./-]', '_', rel.split('/', 1)[1].lower())
    try:
        img = png.read(src)
    except Exception:
        return None
    meta = {}
    if os.path.exists(src + '.mcmeta'):
        try:
            meta = {k: v for k, v in load(src + '.mcmeta').items() if k == 'animation'}
        except Exception:
            meta = {}
    if img.h != img.w:
        if img.h % img.w:
            return None
        meta.setdefault('animation', {})
    copy(src, 'assets/chipped/textures/%s.png' % to)
    if to.startswith('block/chisel/basalt/'):
        out = os.path.join(OUT, 'assets/chipped/textures', to + '.png')
        png.write(out, blackstone.basalt(png.read(out), blackstone.CHISEL_BASALT_SRC))
    if meta:
        wjson('assets/chipped/textures/%s.png.mcmeta' % to, meta)
    made[tex] = 'chipped:' + to
    return made[tex]

def layered(texes):
    """Chisel textures put one over another, bottom first: one texture's id, or None."""
    key = tuple(texes)
    if key in made:
        return made[key]
    made[key] = None
    imgs, metas = [], []
    for t in texes:
        if not t.startswith('chisel:'):
            return None
        src = tex_file(t)
        if src is None:
            return None
        try:
            imgs.append(png.read(src))
        except Exception:
            return None
        try:
            metas.append(load(src + '.mcmeta').get('animation') if os.path.exists(src + '.mcmeta') else None)
        except Exception:
            metas.append(None)
    # From the last opaque layer up: nothing under it shows.
    start = max([i for i, im in enumerate(imgs) if im.opaque()] or [0])
    if len(imgs) - start == 1:
        made[key] = chisel_png(texes[start])
        return made[key]
    imgs, metas = imgs[start:], metas[start:]
    to = 'block/chisel/layered/' + hashlib.sha1('|'.join(texes[start:]).encode()).hexdigest()[:12]
    out = png.over(imgs)
    p = os.path.join(OUT, 'assets/chipped/textures', to + '.png')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    png.write(p, out)
    if out.h != out.w:
        anim = max(((m, im.frames()) for m, im in zip(metas, imgs)), key=lambda x: x[1])[0] or {}
        wjson('assets/chipped/textures/%s.png.mcmeta' % to, {'animation': anim})
    made[key] = 'chipped:' + to
    return made[key]

def face_tex(layers):
    if len(layers) == 1:
        t = layers[0]
        return chisel_png(t) if t.startswith('chisel:') else vanilla_tex(t)
    return layered(layers)

def cube_model(defaults, form):
    """A variant's model, flattened to one texture a face: the model json, or None."""
    kind = form.get('model', defaults.get('model', 'cube_all'))
    got = flatten(kind)
    if got is None:
        return None
    textures, faces = got
    textures = {**textures, **defaults.get('textures', {}), **form.get('textures', {})}
    out, tint = {}, False
    for d in DIRS:
        layers = []
        for ref, tinted in faces[d]:
            t = resolve(ref, textures)
            if t is None:
                return None
            layers.append(t if ':' in t else 'minecraft:' + t)
            tint |= tinted
        if not layers:
            return None
        out[d] = face_tex(layers)
        if out[d] is None:
            return None
    if len(set(out.values())) == 1 and not tint:
        return {'parent': 'minecraft:block/cube_all', 'textures': {'all': out['up']}}
    faces = {d: {'texture': '#' + d, 'cullface': d, **({'tintindex': 0} if tint else {})} for d in DIRS}
    return {'parent': 'minecraft:block/block', 'textures': {**out, 'particle': out['north']},
            'elements': [{'from': [0, 0, 0], 'to': [16, 16, 16], 'faces': faces}]}

def tex_of(defaults, form, *keys):
    textures = {**defaults.get('textures', {}), **(form or {}).get('textures', {})}
    out = []
    for k in keys:
        t = resolve('#' + k, textures)
        t = chisel_png(t) if t and t.startswith('chisel:') else (vanilla_tex(t) if t else None)
        if t is None:
            return None
        out.append(t)
    return out

def chisel_family(state, variant):
    """(template, group, kind) of a Chisel variant, or None to leave it out."""
    if state in ('auto_chisel', 'testblock', 'glasspane'):
        return None
    m = re.fullmatch(r'glass_stained/(\w+)', state)
    if m and m.group(1) in COLORS:
        t = 'minecraft:%s_stained_glass' % COLORS[m.group(1)]
        return t, t, 'cube'
    m = re.fullmatch(r'glasspane_stained/(\w+)/.+', state)
    if m and m.group(1) in COLORS:
        t = 'minecraft:%s_stained_glass_pane' % COLORS[m.group(1)]
        return t, t, 'pane'
    if state.startswith('glasspane/'):
        return 'minecraft:glass_pane', 'minecraft:glass_pane', 'pane'
    if state.startswith('ironpane/'):
        return 'minecraft:iron_bars', 'minecraft:iron_bars', 'bars'
    color = COLORS.get(variant.split('_')[-1]) or COLORS.get(variant)
    if state in ('carpet', 'wool', 'concrete_powder') and color:
        t = 'minecraft:%s_%s' % (color, state)
        return t, t, 'carpet' if state == 'carpet' else 'cube'
    m = re.fullmatch(r'concrete_(\w+)', state)
    if m and m.group(1) in COLORS:
        t = 'minecraft:%s_concrete' % COLORS[m.group(1)]
        return t, t, 'cube'
    m = re.fullmatch(r'(planks|thinwood)-(.+)', state)
    if m:
        wood = {'dark-oak': 'dark_oak', 'dark': 'dark_oak'}.get(m.group(2), m.group(2))
        t = 'minecraft:%s_planks' % wood
        return t, t, 'cube'
    if state.startswith('bookshelf_'):
        return 'minecraft:bookshelf', 'minecraft:bookshelf', 'cube'
    same = {'andesite': 'andesite', 'diorite': 'diorite', 'granite': 'granite', 'basalt': 'basalt',
            'bricks': 'bricks', 'cobblestone': 'cobblestone', 'cobblestonemossy': 'mossy_cobblestone',
            'diamond': 'diamond_block', 'emerald': 'emerald_block', 'gold': 'gold_block', 'iron': 'iron_block',
            'lapis': 'lapis_block', 'redstone': 'redstone_block', 'quartz': 'quartz_block', 'purpur': 'purpur_block',
            'prismarine': 'prismarine', 'netherbrick': 'nether_bricks', 'netherrack': 'netherrack',
            'endstone': 'end_stone', 'hardenedclay': 'terracotta', 'ice': 'ice', 'icepillar': 'packed_ice',
            'glowstone': 'glowstone', 'dirt': 'dirt', 'stone': 'stone', 'obsidian': 'obsidian', 'glass': 'glass',
            'block_coal': 'coal_block', 'sandstoneyellow': 'sandstone', 'sandstone-scribbles': 'sandstone',
            'sandstonered': 'red_sandstone', 'sandstonered-scribbles': 'red_sandstone',
            'metals/iron': 'iron_block', 'metals/gold': 'gold_block', 'metals/copper': 'waxed_copper_block'}
    if state in same:
        t = 'minecraft:' + same[state]
        return t, t, 'cube'
    own = {'leaves': 'oak_leaves', 'paper': 'white_wool', 'cloud': 'white_wool', 'block_charcoal': 'coal_block',
           'block_coal_coke': 'coal_block', 'concrete': 'light_gray_concrete'}
    t = 'minecraft:' + (own.get(state) or ('iron_block' if state.startswith('metals/') else 'stone'))
    return t, 'chipped:chisel_' + re.sub(r'[^a-z0-9_]', '_', state.lower()), 'cube'

def pane_states(bid, pane, edge):
    """A glass pane's five models and its multipart blockstate, as vanilla's glass pane."""
    for part in ('post', 'side', 'side_alt', 'noside', 'noside_alt'):
        wjson('assets/chipped/models/block/%s_%s.json' % (bid, part),
              {'parent': 'minecraft:block/template_glass_pane_' + part, 'textures': {'pane': pane, 'edge': edge}})
    m = lambda p, y=0: {'model': 'chipped:block/%s_%s' % (bid, p), **({'y': y} if y else {})}
    wjson('assets/chipped/blockstates/%s.json' % bid, {'multipart': [
        {'apply': m('post')},
        {'when': {'north': 'true'}, 'apply': m('side')}, {'when': {'east': 'true'}, 'apply': m('side', 90)},
        {'when': {'south': 'true'}, 'apply': m('side_alt')}, {'when': {'west': 'true'}, 'apply': m('side_alt', 90)},
        {'when': {'north': 'false'}, 'apply': m('noside')}, {'when': {'east': 'false'}, 'apply': m('noside_alt')},
        {'when': {'south': 'false'}, 'apply': m('noside_alt', 90)}, {'when': {'west': 'false'}, 'apply': m('noside', 270)}]})
    wjson('assets/chipped/models/item/%s.json' % bid, {'parent': 'minecraft:item/generated', 'textures': {'layer0': pane}})
    item_model(bid, 'chipped:item/' + bid)

BARS = ['bars_post_ends', 'bars_post', 'bars_cap', 'bars_cap_alt', 'bars_side', 'bars_side_alt']
for b in BARS:
    wjson('assets/chipped/models/block/chisel/%s.json' % b, load(os.path.join(XA, 'models/block', b + '.json')))

def bars_states(bid, bars, edge, side):
    for b in BARS:
        wjson('assets/chipped/models/block/%s_%s.json' % (bid, b), {'parent': 'chipped:block/chisel/' + b,
              'textures': {'bars': bars, 'edge': edge, 'side': side, 'particle': bars}})
    m = lambda p, y=0: {'model': 'chipped:block/%s_%s' % (bid, p), **({'y': y} if y else {})}
    f = 'false'
    wjson('assets/chipped/blockstates/%s.json' % bid, {'multipart': [
        {'apply': m('bars_post_ends')},
        {'when': {'north': f, 'east': f, 'south': f, 'west': f}, 'apply': m('bars_post')},
        {'when': {'north': 'true', 'east': f, 'south': f, 'west': f}, 'apply': m('bars_cap')},
        {'when': {'north': f, 'east': 'true', 'south': f, 'west': f}, 'apply': m('bars_cap', 90)},
        {'when': {'north': f, 'east': f, 'south': 'true', 'west': f}, 'apply': m('bars_cap_alt')},
        {'when': {'north': f, 'east': f, 'south': f, 'west': 'true'}, 'apply': m('bars_cap_alt', 90)},
        {'when': {'north': 'true'}, 'apply': m('bars_side')}, {'when': {'east': 'true'}, 'apply': m('bars_side', 90)},
        {'when': {'south': 'true'}, 'apply': m('bars_side_alt')}, {'when': {'west': 'true'}, 'apply': m('bars_side_alt', 90)}]})
    wjson('assets/chipped/models/item/%s.json' % bid, {'parent': 'minecraft:item/generated', 'textures': {'layer0': bars}})
    item_model(bid, 'chipped:item/' + bid)

def simple_state(bid, model):
    wjson('assets/chipped/models/block/%s.json' % bid, model)
    wjson('assets/chipped/blockstates/%s.json' % bid, {'variants': {'': {'model': 'chipped:block/' + bid}}})
    item_model(bid, 'chipped:block/' + bid)

XBS = os.path.join(XA, 'blockstates')
states = sorted(os.path.relpath(os.path.join(r, f), XBS)[:-5].replace(os.sep, '/')
                for r, _, fs in os.walk(XBS) for f in fs if f.endswith('.json'))
for state in states:
    d = load(os.path.join(XBS, state + '.json'))
    defaults = d.get('defaults', {})
    sid = re.sub(r'[^a-z0-9_]', '_', state.lower())
    top = state.split('/')[0]
    base_name = names.get('tile.chisel.%s.name' % top, top.replace('_', ' ').replace('-', ' ').title())
    variants = d.get('variants', {})
    fam = chisel_family(state, '')
    if fam and fam[2] in ('pane', 'bars'):
        # One block a blockstate file: its connections are the template's states.
        template, group, kind = fam
        bid = 'chisel_' + sid
        t = tex_of(defaults, None, 'pane', 'edge') if kind == 'pane' else tex_of(defaults, None, 'bars', 'edge', 'side')
        if t is None:
            left_out('chisel: %s textures' % kind, state)
            continue
        (pane_states if kind == 'pane' else bars_states)(bid, *t)
        sub = ' '.join(w.replace('-', ' ').title() for w in state.split('/')[1:])
        block(bid, template, group, '%s (%s)' % (base_name, sub), 'chisel')
        continue
    for variant, forms in variants.items():
        form = forms[0] if isinstance(forms, list) else forms
        if not isinstance(form, dict) or '=' in variant or variant == 'inventory':
            continue
        fam = chisel_family(state, variant)
        if fam is None:
            continue
        template, group, kind = fam
        if not exists(template):
            left_out('chisel: no vanilla template', '%s %s' % (state, variant))
            continue
        bid = 'chisel_%s_%s' % (sid, re.sub(r'[^a-z0-9_]', '_', variant.lower()))
        if kind == 'carpet':
            t = tex_of(defaults, form, 'all')
            if t is None:
                left_out('chisel: textures', '%s %s' % (state, variant))
                continue
            simple_state(bid, {'parent': 'minecraft:block/carpet', 'textures': {'wool': t[0]}})
        else:
            model = cube_model(defaults, form)
            if model is None:
                left_out('chisel: model not a plain cube, or a vanilla texture under an overlay', '%s %s' % (state, variant))
                continue
            simple_state(bid, model)
        desc = names.get('tile.chisel.%s.%s.desc.1' % (top, variant)) or variant.replace('-', ' ').replace('_', ' ').title()
        if '/' in state:
            desc = ' '.join(w.replace('-', ' ').title() for w in state.split('/')[1:]) + ', ' + desc
        block(bid, template, group, '%s (%s)' % (base_name, desc), 'chisel')

# ---- Chipped 1.18.2: the vanilla blocks Chipped 1.18.1 gave nothing to ---------------------------
# Iron, raw iron, the logs, doors, leaves and the rest: a group of Chipped 1.18.1's (stone,
# blackstone and so on) gets none of 1.18.2's blocks. Their textures are the recoloured ones of
# `jars/pa1182` (Programmer Art Continuation's colours, by Recolor.java there) where it has one.
if CHIPPED2:
    CA2 = os.path.join(CHIPPED2, 'assets/chipped')
    PAA = os.path.join(PA2, 'assets/chipped') if PA2 else None
    next_n = {}

    def tex_digests(state, ca, extra=()):
        """The md5 of each chipped texture a blockstate's models use, read from `ca`."""
        out, seen, todo = set(), set(), list(models_in(state)) + list(extra)
        while todo:
            ref = todo.pop()
            if not ref.startswith('chipped:') or ref in seen:
                continue
            seen.add(ref)
            src = os.path.join(ca, 'models', ref.split(':', 1)[1] + '.json')
            if not os.path.isfile(src):
                continue
            m = load(src)
            if 'parent' in m:
                todo.append(m['parent'])
            for tex in m.get('textures', {}).values():
                if tex.startswith('chipped:'):
                    tp = os.path.join(ca, 'textures', tex.split(':', 1)[1] + '.png')
                    if os.path.exists(tp):
                        with open(tp, 'rb') as fh:
                            out.add(hashlib.md5(fh.read()).hexdigest())
        return out

    digests_1181 = set()
    for root, _, files in os.walk(os.path.join(CA, 'textures')):
        for fn in files:
            if fn.endswith('.png'):
                with open(os.path.join(root, fn), 'rb') as fh:
                    digests_1181.add(hashlib.md5(fh.read()).hexdigest())

    def same_as_1181(state, ca, im):
        d = tex_digests(state, ca)
        return bool(d) and d <= digests_1181
    for f in sorted(os.listdir(os.path.join(CA2, 'blockstates')), key=lambda f: [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', f)]):
        bid = f[:-5]
        m = re.fullmatch(r'(.+)_(\d+)', bid)
        base, n = (m.group(1), m.group(2)) if m else (bid, None)
        if bid in WORKBENCHES or n is None:
            continue
        if bid in cull.CUT:
            left_out('chipped 1.18.2: cut', '%s (%s)' % (bid, cull.CUT[bid]))
            continue
        template, group = chipped_family(base)
        harsh = group in chipped_groups and base in HARSH
        if group in chipped_groups and not harsh:
            continue
        if not exists(template):
            left_out('chipped 1.18.2: no vanilla template', bid)
            continue
        src_bid = bid
        prefix = ''
        if harsh:
            # numbered on from 1.18.1's, its models and textures apart from 1.18.1's of the same names
            next_n[base] = next_n.get(base, last_1181.get(base, 0)) + 1
            n = str(next_n[base])
            bid = '%s_%s' % (base, n)
            prefix = 'pa1182/'
        if os.path.exists(os.path.join(OUT, 'assets/chipped/blockstates', bid + '.json')):
            left_out('chipped 1.18.2: id taken', bid)
            continue
        state = load(os.path.join(CA2, 'blockstates', f))
        im = os.path.join(CA2, 'models/item', src_bid + '.json')
        miss = chipped_missing(state, CA2, PAA, ['chipped:item/' + src_bid] if os.path.exists(im) else [])
        if miss and miss.startswith('texture'):
            left_out('chipped 1.18.2: missing texture', '%s (%s)' % (src_bid, os.path.basename(miss)))
            if harsh:
                next_n[base] -= 1
            continue
        if harsh and same_as_1181(state, CA2, im):
            left_out('chipped 1.18.2: same textures as a 1.18.1 block', src_bid)
            next_n[base] -= 1
            continue
        try:
            for ref in models_in(state):
                copy_chipped_model(ref, CA2, PAA, prefix)
            if os.path.exists(im):
                copy_chipped_model('chipped:item/' + src_bid, CA2, PAA, prefix)
        except FileNotFoundError as e:
            left_out('chipped 1.18.2: missing model', '%s (%s)' % (src_bid, os.path.basename(str(e))))
            if harsh:
                next_n[base] -= 1
            continue
        if prefix:
            state = swap(state, {r: renamed(r, prefix) for r in models_in(state)})
        modern_door(state)
        wjson('assets/chipped/blockstates/%s.json' % bid, state)
        item = template not in WALL
        if item:
            item_ref = renamed('chipped:item/' + src_bid, prefix) if os.path.exists(im) else models_in(state)[0]
            item_model(bid, item_ref)
        standing = None if item else 'chipped:' + bid.replace('wall_torch', 'torch')
        block(bid, template, group, '%s (Chipped %s)' % (base.replace('_', ' ').title(), n), 'chipped', item, standing)
        if harsh:
            report.setdefault('chipped_1182_harsh', 0)
            report['chipped_1182_harsh'] += 1
        report.setdefault('chipped_1182', 0)
        report['chipped_1182'] += 1

# ---- The chisel: Chisel's iron chisel, the one way between a group's blocks --------------------
copy(os.path.join(XA, 'textures/items/chisel_iron.png'), 'assets/chipped/textures/item/chisel.png')
wjson('assets/chipped/models/item/chisel.json', {'parent': 'minecraft:item/handheld', 'textures': {'layer0': 'chipped:item/chisel'}})
item_model('chisel', 'chipped:item/chisel')
wjson('data/chipped/horizon/item/chisel.json', {'template': 'minecraft:iron_sword', 'max_stack_size': 1, 'components': {
    'minecraft:item_name': {'translate': 'item.chipped.chisel'}, 'minecraft:max_damage': 500,
    'minecraft:attribute_modifiers': [
        {'type': 'minecraft:attack_damage', 'id': 'minecraft:base_attack_damage', 'amount': 2, 'operation': 'add_value', 'slot': 'mainhand'}]}})
lang['item.chipped.chisel'] = 'Chisel'
wjson('data/chipped/recipe/chisel.json', {'type': 'minecraft:crafting_shaped', 'category': 'tools',
    'key': {'I': 'minecraft:iron_ingot', 'S': 'minecraft:stick'}, 'pattern': [' I', 'S '],
    'result': {'id': 'chipped:chisel', 'count': 1}})

# ---- Block Carpentry's frames: shapes that take on the look of the block put in them -----------
# Each frame is its vanilla template's shape and behaviour (a door opens, a fence joins), drawn by
# the native part from its block entity: the frame's own texture while empty, the block's put in
# it once filled. Its block model is empty but for its breaking particles.
BC = sys.argv[5] if len(sys.argv) > 5 else None
FRAMES = [  # id, name, template, item model (parent, texture keys) or a flat item texture
    ('frameblock', 'Frame Block', 'minecraft:oak_planks', ('minecraft:block/cube_all', ['all'])),
    ('frame_slab', 'Frame Slab', 'minecraft:oak_slab', ('minecraft:block/slab', ['bottom', 'top', 'side'])),
    ('frame_stairs', 'Frame Stairs', 'minecraft:oak_stairs', ('minecraft:block/stairs', ['bottom', 'top', 'side'])),
    ('frame_slope', 'Frame Slope', 'minecraft:oak_stairs', ('minecraft:block/stairs', ['bottom', 'top', 'side'])),
    ('frame_wall', 'Frame Wall', 'minecraft:cobblestone_wall', ('minecraft:block/wall_inventory', ['wall'])),
    ('frame_fence', 'Frame Fence', 'minecraft:oak_fence', ('minecraft:block/fence_inventory', ['texture'])),
    ('frame_fence_gate', 'Frame Fence Gate', 'minecraft:oak_fence_gate', ('minecraft:block/template_fence_gate', ['texture'])),
    ('frame_door', 'Frame Door', 'minecraft:oak_door', 'item/frame_door'),
    ('frame_trapdoor', 'Frame Trapdoor', 'minecraft:oak_trapdoor', ('minecraft:block/template_trapdoor_bottom', ['texture'])),
    ('frame_pane', 'Frame Pane', 'minecraft:glass_pane', 'block/frame'),
    ('frame_carpet', 'Frame Carpet', 'minecraft:white_carpet', ('minecraft:block/carpet', ['wool'])),
    ('frame_ladder', 'Frame Ladder', 'minecraft:ladder', 'block/frame_ladder'),
    ('frame_button', 'Frame Button', 'minecraft:oak_button', ('minecraft:block/button_inventory', ['texture'])),
    ('frame_pressure_plate', 'Frame Pressure Plate', 'minecraft:oak_pressure_plate', ('minecraft:block/pressure_plate_up', ['texture'])),
    ('frame_layered_block', 'Frame Layered Block', 'minecraft:snow', ('minecraft:block/snow_height2', ['texture', 'particle'])),
    ('illusion_block', 'Illusion Block', 'minecraft:oak_planks', ('minecraft:block/cube_all', ['all'])),
    ('frame_edged_slope', 'Frame Edged Slope', 'minecraft:oak_stairs', ('minecraft:block/stairs', ['bottom', 'top', 'side'])),
    ('falling_frameblock', 'Falling Frame Block', 'minecraft:sand', ('minecraft:block/cube_all', ['all'])),
    ('frame_bed', 'Frame Bed', 'minecraft:white_bed', ('minecraft:block/slab', ['bottom', 'top', 'side'])),
    ('frame_chest', 'Frame Chest', 'minecraft:chest', ('minecraft:block/cube_all', ['all'])),
    ('frame_daylight_detector', 'Frame Daylight Detector', 'minecraft:daylight_detector',
     ('minecraft:block/slab', ['bottom', 'top', 'side'])),
]
# Each shape's illusion twin: the same frame, with the illusion's look while empty.
ILLUSIONS = ['bed', 'button', 'carpet', 'chest', 'daylight_detector', 'door', 'fence', 'fence_gate', 'ladder',
             'layered_block', 'pane', 'pressure_plate', 'slab', 'stairs', 'trapdoor', 'wall']
_by_id = {f[0]: f for f in FRAMES}
for _s in ILLUSIONS:
    _bid, _name, _template, _model = _by_id['frame_' + _s]
    if _model == 'block/frame':
        _model = 'block/illusion'
    FRAMES.append(('illusion_' + _s, _name.replace('Frame ', 'Illusion '), _template, _model))

def frame_png(path, inner):
    """A 16x16 wooden frame: a dark rim, a lighter border, a brace corner to corner, `inner` within."""
    px = bytearray()
    for y in range(16):
        for x in range(16):
            edge = min(x, y, 15 - x, 15 - y)
            if edge == 0:
                c = (0x5a, 0x43, 0x26)
            elif edge == 1:
                c = (0xa0, 0x7f, 0x4c)
            elif edge == 2:
                c = (0x7a, 0x5e, 0x36)
            elif abs(x - y) <= 1:
                c = (0x8c, 0x6c, 0x3e) if x != y else (0xa0, 0x7f, 0x4c)
            else:
                c = inner if (x + y) % 4 else tuple(max(0, v - 18) for v in inner)
            px += bytes((*c, 255))
    p = os.path.join(OUT, 'assets/chipped/textures', path + '.png')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    png.write(p, png.Image(16, 16, px))

frames = []
if BC:
    BA = os.path.join(BC, 'assets/blockcarpentry')
    frame_png('block/frame', (0xc8, 0xa8, 0x72))
    frame_png('block/illusion', (0xb4, 0x92, 0xd6))
    copy(os.path.join(BA, 'textures/block/frame_ladder.png'), 'assets/chipped/textures/block/frame_ladder.png')
    for t in ('frame_door', 'hammer'):
        copy(os.path.join(BA, 'textures/item/%s.png' % t), 'assets/chipped/textures/item/%s.png' % t)
    wjson('assets/chipped/models/block/frame_empty.json', {'textures': {'particle': 'chipped:block/frame'}})
    wjson('assets/chipped/models/block/illusion_empty.json', {'textures': {'particle': 'chipped:block/illusion'}})
    for bid, name, template, model in FRAMES:
        full = 'chipped:' + bid
        tex = 'chipped:block/' + ('illusion' if bid.startswith('illusion') else 'frame')
        props = {'occludes': False}
        if template == 'minecraft:snow':
            props['random_ticks'] = False  # no melting
        wjson('data/chipped/horizon/block/%s.json' % bid, {'template': template, 'item': True, 'properties': props})
        wjson('assets/chipped/blockstates/%s.json' % bid, {'variants': {'': {'model': 'chipped:block/%s_empty' % (
            'illusion' if bid.startswith('illusion') else 'frame')}}})
        if isinstance(model, tuple):
            parent, keys = model
            wjson('assets/chipped/models/item/%s.json' % bid, {'parent': parent, 'textures': {k: tex for k in keys}})
        else:
            wjson('assets/chipped/models/item/%s.json' % bid, {'parent': 'minecraft:item/generated',
                  'textures': {'layer0': 'chipped:' + model}})
        item_model(bid, 'chipped:item/' + bid)
        # Its own drop: a door's lower half, a bed's head, a double slab two, as vanilla's.
        src = os.path.join(VLOOT, template.split(':')[1] + '.json')
        if template in ('minecraft:oak_door', 'minecraft:oak_slab', 'minecraft:white_bed') and os.path.exists(src):
            loot = swap(load(src), {template: full})
        else:
            loot = {'type': 'minecraft:block', 'pools': [{'rolls': 1, 'entries': [{'type': 'minecraft:item', 'name': full}],
                    'conditions': [{'condition': 'minecraft:survives_explosion'}]}]}
        loot['random_sequence'] = 'chipped:blocks/' + bid
        wjson('data/chipped/loot_table/blocks/%s.json' % bid, loot)
        for tag in BLOCK_TAGS.get(template, []):
            if tag not in ('planks',):
                out_tags['block'].setdefault(tag, []).append(full)
        lang['block.chipped.' + bid] = name
        frames.append(full)
    # The hammer: empties a frame, giving the block back.
    wjson('assets/chipped/models/item/hammer.json', {'parent': 'minecraft:item/handheld', 'textures': {'layer0': 'chipped:item/hammer'}})
    item_model('hammer', 'chipped:item/hammer')
    wjson('data/chipped/horizon/item/hammer.json', {'template': 'minecraft:stick', 'max_stack_size': 1,
          'components': {'minecraft:item_name': {'translate': 'item.chipped.hammer'}}})
    lang['item.chipped.hammer'] = 'Hammer'
    # Block Carpentry's recipes, for the blocks here, in today's recipe format.
    def item_of(v):
        if isinstance(v, list):
            v = v[0]
        if isinstance(v, dict):
            v = v['item'] if 'item' in v else '#' + v['tag']
        return v.replace('blockcarpentry:', 'chipped:')
    have = {b for b, *_ in FRAMES} | {'hammer'}
    for f in sorted(os.listdir(os.path.join(BC, 'data/blockcarpentry/recipes'))):
        r = load(os.path.join(BC, 'data/blockcarpentry/recipes', f))
        out_id = r.get('result', {}).get('item', '').split(':')[-1]
        if out_id not in have or r.get('type') != 'minecraft:crafting_shaped':
            continue
        keys = {k: item_of(v) for k, v in r['key'].items()}
        if any(v.startswith('chipped:') and v.split(':')[1] not in have for v in keys.values()):
            continue
        wjson('data/chipped/recipe/%s' % f, {'type': 'minecraft:crafting_shaped', 'category': 'building',
              'pattern': r['pattern'], 'key': keys,
              'result': {'id': 'chipped:' + out_id, 'count': r['result'].get('count', 1)}})
    tabs['frames'] = frames + ['chipped:hammer']

# ---- Trash Cans' Item Trash Can (by SuperMartijn642): what goes in is gone ------------------------
TC = sys.argv[6] if len(sys.argv) > 6 else None
trash = []
if TC:
    TA = os.path.join(TC, 'assets/trashcans')
    copy(os.path.join(TA, 'textures/trash_can_items.png'), 'assets/chipped/textures/block/trash_can_items.png')
    shape = load(os.path.join(TA, 'models/trash_can.json'))
    wjson('assets/chipped/models/block/trash_can.json', shape)
    wjson('assets/chipped/models/block/item_trash_can.json',
          {'parent': 'chipped:block/trash_can', 'textures': {'all': 'chipped:block/trash_can_items'}})
    wjson('assets/chipped/blockstates/item_trash_can.json', {'variants': {'': {'model': 'chipped:block/item_trash_can'}}})
    wjson('assets/chipped/models/item/item_trash_can.json', {'parent': 'chipped:block/item_trash_can'})
    item_model('item_trash_can', 'chipped:item/item_trash_can')
    # A chest's shape and its way of holding a mod container; drawn as its own model.
    wjson('data/chipped/horizon/block/item_trash_can.json', {'template': 'minecraft:chest', 'item': True,
          'properties': {'occludes': False, 'render_shape': 'MODEL', 'sounds': 'minecraft:stone', 'requires_tool': True}})
    wjson('data/chipped/loot_table/blocks/item_trash_can.json', {'type': 'minecraft:block',
          'random_sequence': 'chipped:blocks/item_trash_can',
          'pools': [{'rolls': 1, 'entries': [{'type': 'minecraft:item', 'name': 'chipped:item_trash_can'}],
                     'conditions': [{'condition': 'minecraft:survives_explosion'}]}]})
    out_tags['block'].setdefault('mineable/pickaxe', []).append('chipped:item_trash_can')
    # Its recipe, with vanilla's stone, cobblestone and chest for the `c:` tags.
    wjson('data/chipped/recipe/item_trash_can.json', {'type': 'minecraft:crafting_shaped', 'category': 'misc',
          'pattern': ['AAA', 'BCB', 'BBB'],
          'key': {'A': 'minecraft:stone', 'B': '#minecraft:stone_crafting_materials', 'C': 'minecraft:chest'},
          'result': {'id': 'chipped:item_trash_can', 'count': 1}})
    lang['block.chipped.item_trash_can'] = 'Item Trash Can'
    trash.append('chipped:item_trash_can')

# ---- Other mods' stones of the same name, in their group ------------------------------------------
# Structure Add-on's limestone and marble join Chisel's limestone and marble (first, as a vanilla
# block heads its group), and its andesite and basalt join vanilla's: the chisel and the stonecutter
# turn them into one another. Without Structure Add-on they are simply not there.
ALT_STONES = [('structure_addon:limestone', 'chisel_limestone'), ('structure_addon:marble', 'chisel_marble'),
              ('structure_addon:andesite', 'minecraft:andesite'), ('structure_addon:basalt', 'minecraft:basalt')]
alt_ids = set()
for alt, into in ALT_STONES:
    if into.startswith('minecraft:'):
        key = into if into in groups else None
    else:
        key = next((g for g in group_order if groups[g] and groups[g][0].startswith('chipped:%s_' % into)
                    and not groups[g][0].startswith('chipped:%spillar' % into)), None)
    if key is None:
        left_out('alt stone: no group', alt)
        continue
    g = groups[key]
    g.insert(1 if g[0].startswith('minecraft:') else 0, alt)
    alt_ids.add(alt)

# ---- Vanilla families joined: smooth basalt chisels into basalt, mossy cobblestone into cobblestone, ...
families.join_families(groups, group_order, families.FAMILIES)

# ---- Each group's item tag (`#chipped:group/<group>`), for the crafting recipes below --------------
# 0.5.0 also cut every block of a group from that tag in the stonecutter. 0.5.1 drops those recipes:
# a group of n blocks made n recipes of n items each (343,026 entries in all, synced to every player),
# which cost a lot of memory. The chisel still turns any block of a group into the rest.
itemless_set = set(itemless) | {'minecraft:wall_torch', 'minecraft:redstone_wall_torch'}
cut = 0
for key in group_order:
    members = [b for b in groups[key] if b not in itemless_set]
    if len(members) < 2:
        continue
    slug = key.split(':', 1)[1]
    wjson('data/chipped/tags/item/group/%s.json' % slug,
          {'values': [{'id': b, 'required': False} if b in alt_ids else b for b in members]})
report['stonecutting'] = cut

# ---- Crafting: a way into the groups that have no vanilla block ----------------------------------
# Chisel's own stones (ancient stone, laboratory, factory, brownstone...) and Chipped's wood glass have
# no vanilla block to chisel or cut from, so each gets a crafting recipe from vanilla things (after
# Chisel's own: a ring of eight of a block around one thing that colours or marks it). Once one block
# of the group is made, the chisel turns it into the rest.
member_group = {b: k for k in group_order for b in groups[k]}
def ing(x):  # 'G:<block>' is any block of that block's group
    if x.startswith('G:'):
        return '#chipped:group/' + member_group['chipped:' + x[2:]].split(':', 1)[1]
    return x if ':' in x else 'minecraft:' + x
def ring(out, around, middle, count=8):
    return (out, {'type': 'minecraft:crafting_shaped', 'key': {'A': ing(around), 'M': ing(middle)},
                  'pattern': ['AAA', 'AMA', 'AAA']}, count)
def square(out, a, b=None, count=4):
    return (out, {'type': 'minecraft:crafting_shaped', 'key': {'A': ing(a), 'B': ing(b or a)},
                  'pattern': ['AB', 'BA']}, count)
def shapeless(out, items, count=1):
    return (out, {'type': 'minecraft:crafting_shapeless', 'ingredients': [ing(i) for i in items]}, count)
CRAFTS = [
    ring('chisel_ancient_stone_raw', 'stone_bricks', 'gold_nugget'),
    ring('chisel_arcane_stone_raw', 'stone_bricks', 'amethyst_shard'),
    ring('chisel_bloodmagic_blankrune', 'stone_bricks', 'redstone_block'),
    ring('chisel_temple_bricks', 'stone_bricks', 'cyan_dye'),
    shapeless('chisel_templemossy_bricks', ['G:chisel_temple_bricks', 'vine']),
    ('chisel_block_charcoal_raw', {'type': 'minecraft:crafting_shaped', 'key': {'C': 'minecraft:charcoal'},
                                   'pattern': ['CCC', 'CCC', 'CCC']}, 1),
    ring('chisel_certus_raw', 'quartz_block', 'light_blue_dye'),
    ring('chisel_antiblock_white', 'stone', 'glowstone_dust'),
    ring('chisel_factory_plating', 'stone', 'iron_ingot'),
    ring('chisel_laboratory_largetile', 'stone', 'quartz'),
    ring('chisel_valentines_1', 'stone', 'pink_dye'),
    ring('chisel_futura_controller', 'smooth_stone', 'redstone'),
    ring('chisel_tyrian_tyrian', 'smooth_stone', 'iron_ingot'),
    ring('chisel_brownstone_default', 'sandstone', 'brown_dye'),
    ring('chisel_cloud_cloud', 'white_wool', 'feather'),
    square('chisel_concrete_default', 'gravel', 'sand'),
    square('chisel_marble_raw', 'calcite'),
    square('chisel_limestone_raw', 'dripstone_block'),
    ('chisel_marblepillar_default', {'type': 'minecraft:crafting_shaped', 'key': {'M': ing('G:chisel_marble_raw')},
                                     'pattern': ['M', 'M', 'M']}, 3),
    ('chisel_marbleslab_marble_blocks', {'type': 'minecraft:crafting_shaped', 'key': {'M': ing('G:chisel_marble_raw')},
                                         'pattern': ['MMM']}, 6),
    ring('chisel_paper_plain', 'paper', 'stick'),
    ring('chisel_technical_scaffold', 'iron_bars', 'redstone'),
    ring('chisel_technical_new_sturdy', 'iron_bars', 'copper_ingot'),
    ring('chisel_voidstone_raw', 'obsidian', 'ender_pearl'),
    shapeless('chisel_voidstone_animated_raw', ['G:chisel_voidstone_raw', 'glowstone_dust']),
    shapeless('chisel_voidstone_runes_purple', ['G:chisel_voidstone_raw', 'amethyst_shard']),
]
# Chisel's metals have no vanilla ingot of their own: eight of the nearest vanilla metal, marked by the middle.
for metal, around, middle in [('aluminum', 'iron_ingot', 'white_dye'), ('bronze', 'copper_ingot', 'iron_ingot'),
                              ('cobalt', 'iron_ingot', 'blue_dye'), ('electrum', 'gold_ingot', 'iron_ingot'),
                              ('invar', 'iron_ingot', 'gray_dye'), ('lead', 'iron_ingot', 'purple_dye'),
                              ('nickel', 'iron_ingot', 'yellow_dye'), ('platinum', 'iron_ingot', 'light_blue_dye'),
                              ('silver', 'iron_ingot', 'light_gray_dye'), ('steel', 'iron_ingot', 'coal'),
                              ('tin', 'iron_ingot', 'bone_meal'), ('uranium', 'iron_ingot', 'lime_dye')]:
    CRAFTS.append(ring('chisel_metals_%s_scaffold' % metal, around, middle))
# Chipped's wood glass: glass framed in planks; its panes from it, like vanilla's.
for wood in ['oak', 'spruce', 'birch', 'jungle', 'acacia', 'dark_oak', 'crimson', 'warped']:
    if 'chipped:%s_wood_glass_1' % wood not in member_group:
        continue
    CRAFTS.append(('%s_wood_glass_1' % wood, {'type': 'minecraft:crafting_shaped',
                   'key': {'P': 'minecraft:%s_planks' % wood, 'G': 'minecraft:glass'},
                   'pattern': ['PGP', 'G G', 'PGP']}, 4))
    CRAFTS.append(('%s_wood_glass_pane_1' % wood, {'type': 'minecraft:crafting_shaped',
                   'key': {'G': ing('G:%s_wood_glass_1' % wood)}, 'pattern': ['GGG', 'GGG']}, 16))
# The transparent scaffold: a hollow ring of iron bars.
CRAFTS.append(('chisel_technical_scaffoldtransparent', {'type': 'minecraft:crafting_shaped',
               'key': {'A': 'minecraft:iron_bars'}, 'pattern': ['AAA', 'A A', 'AAA']}, 4))
crafted = set()
for out, recipe, count in CRAFTS:
    b = 'chipped:' + out
    assert b in member_group and b not in itemless_set, b
    crafted.add(member_group[b])
    wjson('data/chipped/recipe/crafting/%s.json' % out,
          {**recipe, 'category': 'building', 'result': {'id': b, 'count': count}})
# Coke: coal blocks baked, as Chisel's coke came from coal.
for kind, t in [('smelting', 200), ('blasting', 100)]:
    wjson('data/chipped/recipe/crafting/chisel_block_coal_coke_raw_%s.json' % kind,
          {'type': 'minecraft:' + kind, 'category': 'blocks', 'ingredient': 'minecraft:coal_block',
           'result': {'id': 'chipped:chisel_block_coal_coke_raw'}, 'experience': 0.1, 'cookingtime': t})
crafted.add(member_group['chipped:chisel_block_coal_coke_raw'])
# Every group without a vanilla block can now be made.
missing = [k for k in group_order if not groups[k][0].startswith('minecraft:') and k not in crafted]
assert not missing, missing
report['crafting'] = len(CRAFTS) + 2

# ---- The groups, for the native part ------------------------------------------------------------
NATIVE = os.path.join(os.path.dirname(os.path.abspath(OUT)), 'native-sdk/src/groups.rs')
with open(NATIVE, 'w', newline='\n') as f:
    f.write('// Written by gen.py: each group, its vanilla block first (when it has one), then its variants.\n')
    f.write('pub const GROUPS: &[&[&str]] = &[\n')
    for g in group_order:
        f.write('    &[%s],\n' % ', '.join('"%s"' % i for i in groups[g]))
    f.write('];\n\n// Blocks with no item (wall torches): turned on the wall, never in the menu.\n')
    f.write('\n// Block Carpentry\'s frames, which a block put in them draws.\n')
    f.write('pub const FRAMES: &[&str] = &[%s];\n' % ', '.join('"%s"' % i for i in frames))
    f.write('pub const ITEMLESS: &[&str] = &[%s];\n' % ', '.join('"%s"' % i for i in ['minecraft:wall_torch', 'minecraft:redstone_wall_torch'] + itemless))

# ---- The mod's own files ---------------------------------------------------------------------
wjson('data/chipped/horizon/creative_tab/chipped.json', {'title': 'itemGroup.chipped.chipped', 'icon': 'chipped:chisel',
      'items': ['chipped:chisel'] + trash + tabs['chipped']})
wjson('data/chipped/horizon/creative_tab/chisel.json', {'title': 'itemGroup.chipped.chisel', 'icon': tabs['chisel'][0],
      'items': tabs['chisel']})
if frames:
    wjson('data/chipped/horizon/creative_tab/frames.json', {'title': 'itemGroup.chipped.frames', 'icon': 'chipped:frameblock',
          'items': tabs['frames']})
    lang['itemGroup.chipped.frames'] = 'Frames'
lang['itemGroup.chipped.chipped'] = 'Chipped'
lang['itemGroup.chipped.chisel'] = 'Chisel'
wjson('assets/chipped/lang/en_us.json', lang)
# The transparent scaffold is scaffolding with no height limit: nothing collides with it and it needs no
# support; the native part's scaffold-climb holds a player in it still, up when jumping, down when sneaking.
# It breaks as scaffolding does: at once, by hand, with scaffolding's sounds.
SCAFFOLD_BREAK = {'hardness': 0.0, 'requires_tool': False, 'sounds': 'minecraft:scaffolding'}
wjson('data/chipped/horizon/block/chisel_technical_scaffoldtransparent.json',
      {'template': 'minecraft:stone', 'item': True, 'properties': {'occludes': False, **SCAFFOLD_BREAK},
       'collision_shapes': {'default': []}})
for kind, tags in out_tags.items():
    for tag, values in tags.items():
        wjson('data/minecraft/tags/%s/%s.json' % (kind, tag), {'values': values})
with open(os.path.join(OUT, 'horizon-mod.toml'), 'w', newline='\n') as f:
    f.write('''id = "block_variety"
name = "Block Variety"
version = "%s"
description = "Every block of Chipped (by Terrarium) and Chisel (by the Chisel team), turned into one another with the chisel, and the frames of Block Carpentry (by PianoManu), which take on the look of any block put in them, and the Item Trash Can of Trash Cans (by SuperMartijn642) (needs block_variety_native). No crafting stations: hold blocks in your offhand and use the chisel, or use it on a placed block."
authors = ["Terrarium (Chipped)", "Chisel team (Chisel)", "PianoManu (Block Carpentry)", "SuperMartijn642 (Trash Cans)", "mxpbxb (Horizon port)"]
api = "0.2"
side = "both"
capabilities = ["registries"]
''' % VERSION)
# ---- Everything moved from the namespace `chipped` to `block_variety` -----------------------------
NS = 'block_variety'
for top in ('assets', 'data'):
    src = os.path.join(OUT, top, 'chipped')
    if os.path.isdir(src):
        shutil.move(src, os.path.join(OUT, top, NS))
SWAPS = [('chipped:', NS + ':'), ('block.chipped.', 'block.%s.' % NS), ('item.chipped.', 'item.%s.' % NS),
         ('itemGroup.chipped.', 'itemGroup.%s.' % NS)]
for r, _, fs in os.walk(OUT):
    for f in fs:
        if f.endswith(('.json', '.mcmeta')):
            path = os.path.join(r, f)
            s = open(path, encoding='utf-8').read()
            n = s
            for a, b in SWAPS:
                n = n.replace(a, b)
            if n != s:
                open(path, 'w', encoding='utf-8', newline='\n').write(n)
s = open(NATIVE).read().replace('"chipped:', '"%s:' % NS)
open(NATIVE, 'w', newline='\n').write(s)
# The chisel screen's names of them.
import subprocess
subprocess.run([sys.executable, '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools', 'names.py'),
                OUT, NATIVE, os.path.join(os.path.dirname(NATIVE), 'names.rs')], check=True)
summary = {'blocks': report['blocks'], 'chipped_1182': report.get('chipped_1182', 0),
           'stonecutting': report['stonecutting'], 'crafting': report['crafting'], 'chipped': len(tabs['chipped']), 'chisel': len(tabs['chisel']), 'frames': len(frames),
           'itemless': len(itemless), 'groups': len(group_order), 'biggest_group': max(len(g) for g in groups.values()),
           'left_out': {k: len(v) for k, v in report['left_out'].items()}}
with open(os.path.join(os.path.dirname(os.path.abspath(OUT)), 'report.json'), 'w') as f:
    json.dump({**summary, 'left_out_list': report['left_out']}, f, indent=1)
print(json.dumps(summary, indent=1))
