"""MrCrayfish's Furniture Mod: Refurbished (by MrCrayfish, used with his permission): its furniture as
Block Variety's blocks, each kind one chisel group (every chair chisels into every other chair).

The furniture is placed as its own facing, and drawn by Refurbished's own models and textures. Most
of it is decoration. The native part (`furniture.rs`) makes the chairs, stools and sofas seats,
the kitchen sinks and basins give water, and the tables join up. Lamps, light switches and ceiling
lights are vanilla's redstone lamp and lever underneath, so they work; lattice fences, hedges and
lattice fence gates are vanilla's fence and fence gate. Each kind is crafted from Refurbished's own
workbench materials, no more than nine, and the chisel gives the rest. Baths, two blocks long,
are left out.

    build(g, rf_dir)   g: gen.py's globals; rf_dir: the unpacked Refurbished jar.
"""
import json
import os

WOODS = ['acacia', 'birch', 'cherry', 'crimson', 'dark_oak', 'jungle', 'mangrove', 'oak', 'spruce', 'warped',
         'bamboo', 'pale_oak']
COLORS = ['black', 'blue', 'brown', 'cyan', 'gray', 'green', 'light_blue', 'light_gray', 'lime', 'magenta',
          'orange', 'pink', 'purple', 'red', 'white', 'yellow']
STONES = ['andesite', 'deepslate', 'diorite', 'granite', 'stone']
PREFIXES = sorted(WOODS + COLORS + STONES + ['azalea', 'light', 'dark'], key=len, reverse=True)
LEFT_OUT = {'bath'}
OPPOSITE = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}
HORIZONTAL = ['north', 'south', 'west', 'east']
# The template each kind copies, when not a horizontal piece of furniture (glazed terracotta's facing).
FENCES = {'lattice_fence': 'minecraft:oak_fence', 'hedge': 'minecraft:oak_fence', 'lattice_fence_gate': 'minecraft:oak_fence_gate'}
LEVERS = {'lightswitch', 'ceiling_light'}
RODS = {'dark_ceiling_fan', 'light_ceiling_fan'}
# Seats, and how high the sitter's seat is over the block's bottom.
SEATS = {'chair': 0.5, 'stool': 0.55, 'sofa': 0.45}
SINKS = {'kitchen_sink', 'basin'}
WOOL = {'sofa', 'stool', 'lamp', 'trampoline', 'door_mat'}
# What a state property is set to when it isn't kept: the plain, closed, unlit piece standing alone.
DEFAULTS = {'tucked': 'false', 'open': 'false', 'lit': 'false', 'powered': 'false', 'enabled': 'false',
            'left': 'false', 'right': 'false', 'hinge': 'left', 'shape': 'default', 'north': 'false',
            'south': 'false', 'east': 'false', 'west': 'false'}


def kind_of(b):
    for p in PREFIXES:
        if b.startswith(p + '_'):
            rest = b[len(p) + 1:]
            # `light_blue_lamp` is a light blue lamp; `light_fridge` a light fridge.
            return rest
    return b


def material(b, kind):
    """(sounds of, hardness, tool tag)"""
    first = b.split('_')[0]
    if kind in ('hedge',) or b == 'azalea_hedge':
        return 'minecraft:oak_leaves', 0.3, 'mineable/hoe'
    if any(b.startswith(w + '_') for w in WOODS) and kind not in WOOL:
        sounds = {'crimson': 'minecraft:crimson_planks', 'warped': 'minecraft:warped_planks',
                  'bamboo': 'minecraft:bamboo_planks', 'cherry': 'minecraft:cherry_planks'}.get(first, 'minecraft:oak_planks')
        return sounds, 2.0, 'mineable/axe'
    if kind in WOOL:
        return 'minecraft:white_wool', 0.8, None
    if any(b.startswith(c + '_') for c in COLORS):
        return 'minecraft:white_concrete', 1.5, 'mineable/pickaxe'
    if any(b.startswith(s + '_') for s in STONES):
        return 'minecraft:stone', 1.5, 'mineable/pickaxe'
    if b.startswith(('light_', 'dark_')) or kind in ('computer', 'television', 'workbench', 'plate', 'frying_pan',
                                                     'post_box', 'recycle_bin', 'doorbell', 'grill', 'cooler'):
        return 'minecraft:iron_block', 2.0, 'mineable/pickaxe'
    return 'minecraft:white_concrete', 1.5, 'mineable/pickaxe'


def parse_key(key):
    return dict(kv.split('=') for kv in key.split(',') if '=' in kv)


def build(g, rf):
    A = os.path.join(rf, 'assets/refurbished_furniture')
    D = os.path.join(rf, 'data/refurbished_furniture')
    wjson, load, copy = g['wjson'], g['load'], g['copy']
    lang, out_tags, groups, group_order, report = g['lang'], g['out_tags'], g['groups'], g['group_order'], g['report']
    rf_lang = load(os.path.join(A, 'lang/en_us.json'))
    taken = {b for k in group_order for b in groups[k]}

    models_used, textures_used = set(), set()

    def rew(obj):
        if isinstance(obj, dict):
            return {k: rew(v) for k, v in obj.items() if k != 'loader'}
        if isinstance(obj, list):
            return [rew(v) for v in obj]
        if isinstance(obj, str):
            return obj.replace('refurbished_furniture:block/', 'chipped:block/rf/').replace(
                'refurbished_furniture:item/', 'chipped:item/rf/')
        return obj

    def model_file(ref):
        ns, path = ref.split(':', 1) if ':' in ref else ('minecraft', ref)
        return os.path.join(A, 'models', path + '.json') if ns == 'refurbished_furniture' else None

    def use_model(ref):
        f = model_file(ref)
        if not f or ref in models_used:
            return
        models_used.add(ref)
        m = load(f)
        if 'parent' in m:
            use_model(m['parent'])
        for t in m.get('textures', {}).values():
            if isinstance(t, str) and t.startswith('refurbished_furniture:'):
                textures_used.add(t)

    def elements(ref, depth=0):
        f = model_file(ref)
        if not f or depth > 8:
            return []
        m = load(f)
        if 'elements' in m:
            return m['elements']
        return elements(m['parent'], depth + 1) if 'parent' in m else []

    def boxes(entry):
        e = entry[0] if isinstance(entry, list) else entry
        if e.get('x', 0):
            return None
        out = []
        for el in elements(e['model']):
            a, b = el['from'], el['to']
            box = [min(a[i], b[i]) for i in range(3)] + [max(a[i], b[i]) for i in range(3)]
            for _ in range((e.get('y', 0) // 90) % 4):
                x1, y1, z1, x2, y2, z2 = box
                box = [16 - z2, y1, x1, 16 - z1, y2, x2]
            box = [round(min(max(v / 16, 0.0), 1.0), 4) for v in box]
            if box[3] - box[0] > 0.001 and box[4] - box[1] > 0.001 and box[5] - box[2] > 0.001 and box not in out:
                out.append(box)
        def vol(bx):
            return (bx[3] - bx[0]) * (bx[4] - bx[1]) * (bx[5] - bx[2])

        def union(p, q):
            return [min(p[i], q[i]) for i in range(3)] + [max(p[i + 3], q[i + 3]) for i in range(3)]

        # Boxes inside others go; then, as Horizon takes 16 boxes a shape at most, the two boxes
        # whose union adds the least join, until 16 are left.
        out = [bx for bx in out if not any(o is not bx and union(o, bx) == o for o in out)]
        while len(out) > 16:
            _, i, j = min((vol(union(out[i], out[j])) - vol(out[i]) - vol(out[j]), i, j)
                          for i in range(len(out)) for j in range(i + 1, len(out)))
            out[i] = union(out[i], out[j])
            del out[j]
            out = [bx for bx in out if not any(o is not bx and union(o, bx) == o for o in out)]
        out.sort(key=lambda bx: -vol(bx))
        return out or [[0, 0, 0, 1, 1, 1]]

    kinds = {}
    for f in sorted(os.listdir(os.path.join(A, 'blockstates'))):
        b = f[:-5]
        k = 'hedge' if b.endswith('_hedge') else kind_of(b)
        # A freezer is a fridge's bottom half, made with it: one group.
        k = 'fridge' if k == 'freezer' else k
        if k in LEFT_OUT:
            g['left_out']('a bath is two blocks long', 'refurbished_furniture:' + b)
            continue
        kinds.setdefault(k, []).append(b)

    seats, sinks, tables, tab = [], [], [], []
    for kind, members in kinds.items():
        # The plain one first: oak, then white, then light, as Refurbished lists them.
        members.sort(key=lambda b: (b.endswith('_freezer'), not b.startswith('oak_'), not b.startswith('white_'), not b.startswith('light_'), b))
        for b in members:
            full = 'chipped:' + b
            assert full not in taken, full
            state = load(os.path.join(A, 'blockstates', b + '.json'))
            sounds, hardness, tool = material(b, kind)
            decl = {'item': True, 'properties': {'occludes': False, 'render_shape': 'MODEL', 'sounds': sounds,
                                                 'hardness': hardness, 'explosion_resistance': hardness * 2,
                                                 'requires_tool': False}}
            if 'multipart' in state:
                decl['template'] = FENCES.get(kind, 'minecraft:oak_fence')
                out_state = state
                for part in state['multipart']:
                    for e in part['apply'] if isinstance(part['apply'], list) else [part['apply']]:
                        use_model(e['model'])
                if kind == 'lattice_fence_gate':
                    out_tags['block'].setdefault('fence_gates', []).append(full)
                else:
                    out_tags['block'].setdefault('fences', []).append(full)
                    if kind == 'lattice_fence':
                        out_tags['block'].setdefault('wooden_fences', []).append(full)
            else:
                variants = [(parse_key(k), v) for k, v in state['variants'].items()]
                names = set().union(*[set(p) for p, _ in variants])

                def pick(want):
                    fits = [(p, v) for p, v in variants if all(p.get(k) == x for k, x in want.items())]
                    fits.sort(key=lambda pv: -sum(pv[0].get(k) == DEFAULTS.get(k) for k in pv[0]))
                    return fits[0][1] if fits else None

                out_v, shapes = {}, None
                if kind in LEVERS:
                    decl['template'] = 'minecraft:lever'
                    for p, v in variants:
                        if all(p.get(k) == DEFAULTS[k] for k in p if k not in ('face', 'facing', 'powered')):
                            out_v['face=%s,facing=%s,powered=%s' % (p['face'], p['facing'], p['powered'])] = v
                    if kind == 'ceiling_light':
                        decl['state_light'] = {'property': 'powered', 'values': {'true': 15, 'false': 0}}
                elif kind in RODS:
                    decl['template'] = 'minecraft:end_rod'
                    decl['properties']['light'] = 0
                    for d in ['north', 'south', 'west', 'east', 'up', 'down']:
                        out_v['facing=' + d] = pick({'facing': d})
                elif kind == 'lamp':
                    decl['template'] = 'minecraft:redstone_lamp'
                    out_v = {'lit=false': pick({'powered': 'false'}), 'lit=true': pick({'powered': 'true'})}
                    shapes = {'default': boxes(out_v['lit=false'])}
                elif kind == 'table':
                    decl['template'] = 'minecraft:oak_planks' if tool == 'mineable/axe' else 'minecraft:stone'
                    decl['state_properties'] = {d: {'type': 'boolean'} for d in HORIZONTAL}
                    for p, v in variants:
                        out_v[','.join('%s=%s' % (d, p[d]) for d in ['east', 'north', 'south', 'west'])] = v
                    shapes = {'default': boxes(pick({d: 'false' for d in HORIZONTAL}))}
                    tables.append('block_variety:' + b)
                elif 'facing' in names:
                    decl['template'] = 'minecraft:white_glazed_terracotta'
                    vals = {}
                    for d in HORIZONTAL:
                        # Refurbished faces the way its placer looked; glazed terracotta the other way.
                        out_v['facing=' + d] = pick({'facing': OPPOSITE[d]})
                        vals[d] = boxes(out_v['facing=' + d])
                    shapes = {'property': 'facing', 'values': vals}
                else:
                    decl['template'] = 'minecraft:oak_planks' if tool == 'mineable/axe' else 'minecraft:stone'
                    out_v = {'': pick({})}
                    shapes = {'default': boxes(out_v[''])}
                assert all(out_v.values()), (b, out_v)
                for v in out_v.values():
                    for e in v if isinstance(v, list) else [v]:
                        use_model(e['model'])
                out_state = {'variants': out_v}
                if shapes and all(s for s in (shapes.get('values') or {'d': shapes.get('default')}).values()):
                    decl['shapes'] = shapes
                    decl['collision_shapes'] = shapes
            wjson('assets/chipped/blockstates/%s.json' % b, rew(out_state))
            wjson('data/chipped/horizon/block/%s.json' % b, decl)
            wjson('data/chipped/loot_table/blocks/%s.json' % b, {
                'type': 'minecraft:block', 'random_sequence': 'chipped:blocks/' + b,
                'pools': [{'rolls': 1, 'bonus_rolls': 0, 'entries': [{'type': 'minecraft:item', 'name': full}],
                           'conditions': [{'condition': 'minecraft:survives_explosion'}]}]})
            if tool:
                out_tags['block'].setdefault(tool, []).append(full)
            item_path = os.path.join(A, 'items', b + '.json')
            if os.path.exists(item_path):
                item = load(item_path)
            else:
                # No item of its own (a freezer, the fridge's bottom half): its block model held.
                first = next(iter(out_state.get('variants', {}).values()), None) or out_state['multipart'][0]['apply']
                first = first[0] if isinstance(first, list) else first
                item = {'model': {'type': 'minecraft:model', 'model': first['model']}}
            wjson('assets/chipped/items/%s.json' % b, rew(item))

            def item_models(o):
                if isinstance(o, dict):
                    if o.get('type') == 'minecraft:model' and isinstance(o.get('model'), str):
                        use_model(o['model'])
                    for v in o.values():
                        item_models(v)
                elif isinstance(o, list):
                    for v in o:
                        item_models(v)
            item_models(item)
            lang['block.chipped.' + b] = rf_lang.get('block.refurbished_furniture.' + b, b.replace('_', ' ').title())
            tab.append(full)
            if kind in SEATS:
                seats.append(('block_variety:' + b, SEATS[kind]))
            if kind in SINKS:
                sinks.append('block_variety:' + b)
            report['blocks'] += 1
        key = 'chipped:' + members[0]
        groups[key] = ['chipped:' + b for b in members]
        group_order.append(key)
        # Its recipe: the plain one's workbench materials, at most nine, shapeless.
        for b in members:
            path = os.path.join(D, 'recipe/constructing', b + '.json')
            if not os.path.exists(path):
                continue
            mats = load(path)['materials']
            ings = []
            for m in mats:
                ing = m['ingredient']
                if not isinstance(ing, str):
                    ings = None
                    break
                if ing.startswith('#refurbished_furniture:'):
                    ings = None
                    break
                if ing.startswith('refurbished_furniture:'):
                    own = ing.split(':', 1)[1]
                    if 'chipped:' + own not in tab:
                        ings = None
                        break
                    ing = 'chipped:' + own
                ings.append([ing, m['count']])
            if not ings:
                continue
            total = sum(c for _, c in ings)
            if total > 9:
                for x in ings:
                    x[1] = max(1, round(x[1] * 9 / total))
                while sum(c for _, c in ings) > 9:
                    max(ings, key=lambda x: x[1])[1] -= 1
            wjson('data/chipped/recipe/furniture_%s.json' % b, {
                'type': 'minecraft:crafting_shapeless', 'category': 'building',
                'ingredients': [i for i, c in ings for _ in range(c)],
                'result': {'id': 'chipped:' + b, 'count': 1}})
            report.setdefault('furniture_recipes', 0)
            report['furniture_recipes'] += 1
            break
        else:
            # No workbench recipe: Refurbished's own crafting one (its ceiling fans), with its ids ours.
            for b in members:
                path = os.path.join(D, 'recipe', b + '.json')
                if not os.path.exists(path):
                    continue
                text = json.dumps(load(path))
                if '#refurbished_furniture:' in text or not load(path)['type'].startswith('minecraft:crafting_'):
                    continue
                wjson('data/chipped/recipe/furniture_%s.json' % b, json.loads(text.replace('refurbished_furniture:', 'chipped:')))
                break
            else:
                raise SystemExit('no recipe for furniture group ' + kind)

    for ref in sorted(models_used):
        path = ref.split(':', 1)[1]
        wjson('assets/chipped/models/%s.json' % path.replace('block/', 'block/rf/', 1).replace('item/', 'item/rf/', 1),
              rew(load(model_file(ref))))
    for ref in sorted(textures_used):
        path = ref.split(':', 1)[1]
        src = os.path.join(A, 'textures', path + '.png')
        dst = 'assets/chipped/textures/%s.png' % path.replace('block/', 'block/rf/', 1).replace('item/', 'item/rf/', 1)
        copy(src, dst)
        if os.path.exists(src + '.mcmeta'):
            copy(src + '.mcmeta', dst + '.mcmeta')
    wjson('data/chipped/horizon/creative_tab/furniture.json', {'title': 'itemGroup.chipped.furniture',
          'icon': 'chipped:oak_chair', 'items': tab})
    lang['itemGroup.chipped.furniture'] = 'Furniture'
    report['furniture'] = len(tab)
    native = os.path.join(os.path.dirname(os.path.abspath(g['OUT'])), 'native-sdk/src/furniture_ids.rs')
    with open(native, 'w', newline='\n') as f:
        f.write('// Written by gen.py: the furniture the native part gives work to.\n')
        f.write('/// Seats, and how high a sitter sits over the block\'s bottom.\n')
        f.write('pub const SEATS: &[(&str, f64)] = &[\n%s];\n' % ''.join('    ("%s", %s),\n' % s for s in seats))
        f.write('/// Sinks and basins: water for a bucket or a bottle.\n')
        f.write('pub const SINKS: &[&str] = &[\n%s];\n' % ''.join('    "%s",\n' % s for s in sinks))
        f.write('/// Tables, which join the tables beside them.\n')
        f.write('pub const TABLES: &[&str] = &[\n%s];\n' % ''.join('    "%s",\n' % s for s in tables))
