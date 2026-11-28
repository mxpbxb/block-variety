"""Vanilla blocks of one family (cobblestone and mossy cobblestone, stone and its bricks, basalt and
smooth basalt, ...) chiselled into one another: each family's groups are joined into one, its vanilla
blocks first."""
FAMILIES = [
    ['cobblestone', 'mossy_cobblestone'],
    ['stone', 'smooth_stone', 'stone_bricks', 'mossy_stone_bricks', 'cracked_stone_bricks', 'chiseled_stone_bricks'],
    ['basalt', 'polished_basalt', 'smooth_basalt'],
    ['deepslate', 'cobbled_deepslate', 'polished_deepslate', 'deepslate_bricks', 'cracked_deepslate_bricks',
     'deepslate_tiles', 'cracked_deepslate_tiles', 'chiseled_deepslate'],
    ['blackstone', 'polished_blackstone', 'polished_blackstone_bricks', 'cracked_polished_blackstone_bricks',
     'chiseled_polished_blackstone'],
    ['sandstone', 'smooth_sandstone', 'cut_sandstone', 'chiseled_sandstone'],
    ['red_sandstone', 'smooth_red_sandstone', 'cut_red_sandstone', 'chiseled_red_sandstone'],
    ['andesite', 'polished_andesite'],
    ['diorite', 'polished_diorite'],
    ['granite', 'polished_granite'],
    ['tuff', 'polished_tuff', 'tuff_bricks', 'chiseled_tuff', 'chiseled_tuff_bricks'],
    ['quartz_block', 'smooth_quartz', 'chiseled_quartz_block', 'quartz_bricks', 'quartz_pillar'],
    ['nether_bricks', 'cracked_nether_bricks', 'chiseled_nether_bricks'],
    ['prismarine', 'prismarine_bricks'],
    ['purpur_block', 'purpur_pillar'],
    ['end_stone', 'end_stone_bricks'],
]

def join_families(groups, group_order, families):
    """Each family's vanilla blocks first, then the variants of every group a member headed."""
    member = {b: k for k in group_order for b in groups[k]}
    for fam in families:
        fam = ['minecraft:' + b for b in fam]
        head = fam[0]
        if head not in groups:
            continue
        vanilla, variants = [], []
        for b in fam:
            if b in groups:
                g = groups[b]
                lead = [x for x in g if x.startswith('minecraft:') or x.startswith('structure_addon:')]
                vanilla += [x for x in lead if x not in vanilla]
                variants += [x for x in g if x not in lead]
                if b != head:
                    groups.pop(b)
                    group_order.remove(b)
            elif b in member:
                raise SystemExit('%s is already in group %s' % (b, member[b]))
            elif b not in vanilla:
                vanilla.append(b)
        # vanilla ids first, Structure Add-on's after them
        vanilla = [x for x in vanilla if x.startswith('minecraft:')] + [x for x in vanilla if not x.startswith('minecraft:')]
        groups[head] = vanilla + variants

