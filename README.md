# Block Variety

A [Horizon](https://playhorizon.dev) port of three decorative block mods in one, a trash can and furniture:

- **Chipped** (by Terrarium), from its 1.18.1 jar: its 2,487 block variants, every block but its
  workbenches; and from its 1.18.2 jar, 2,720 more for the vanilla blocks 1.18.1 gave none to.
- **Chisel** (by the Chisel team): 2,371 of its variants, each a block of its own.
- **Block Carpentry** (by PianoManu): 37 frames that take on the look of any block put in them.
- **Trash Cans** (by SuperMartijn642): its Item Trash Can.
- **MrCrayfish's Furniture Mod: Refurbished** (by MrCrayfish), from its NeoForge 26.2 jar: 443 pieces of
  its furniture.

Ported with the original creators' permission. Their art and designs are theirs.

## The chisel

There are no Chipped workbenches. The chisel does all of it:

- **Right-click with the chisel**: its menu, as Chisel's own. Put blocks in its slot (shift-click
  them in from your inventory) and every block of their group shows beside it, in a grid that
  scrolls, with a search (click it and type part of a name). Click a block and the stack in the
  slot becomes it; right-click and one block does; **Ctrl-click** and the stack and every stack of
  that block in your inventory become it, all at once. What is left in the slot stays in the
  chisel until you take it out.
- **Right-click a placed block** with the chisel: it becomes the next block of its group (sneaking,
  the one before), keeping its facing, connections and the rest of its state.
- **Just Enough Items**: with JEI installed, its Chisel category shows every group, so a block's
  recipes or uses list every block it chisels into. Without JEI nothing changes.

A group is a vanilla block's family, the vanilla block first (stone, obsidian, the planks, glass,
torches, lanterns and the rest), or a Chisel block of its own. [Structure Add-on](https://github.com/mxpbxb/structure-addon)'s
limestone and marble head Chisel's limestone and marble groups, and its andesite and basalt are in
vanilla's, so they turn into those blocks too.

## Crafting

The groups with no vanilla block (Chisel's ancient and arcane stone, laboratory, factory, brownstone,
tyrian, temple, voidstone, its metals and the rest, and Chipped's wood glass) each have a crafting
recipe from vanilla things, mostly a ring of eight of a block around one thing that marks it (factory:
stone around an iron ingot; laboratory: stone around quartz; brownstone: sandstone around brown dye).
Coke is a coal block smelted. Once one block is made, the chisel gives the rest of its group.

## No stonecutter recipes

0.5.0 cut every block of a group in the stonecutter from any block of its group. 0.5.1 removes those
recipes: they took a lot of memory (a group of n blocks made n recipes of n items each, 343,026
entries in all, sent to every player). Use the chisel.

## Shiny blocks and raw blocks

Chipped's newer textures are airbrushed and glossy: smooth gradients, white or pink diagonal shine
streaks, and little pixel noise. Next to Chisel's blocks and the old Minecraft textures they look
out of place. `tools/cull.py` holds the rule and the list (`report.json` shows each block left out
and why):

- A group with only a few such blocks loses them: 7 glowstone and 6 shroomlight.
- In a group drawn that way all through (diamond, emerald, gold, iron and netherite blocks), the
  shine is painted out instead (`deshine`). Each pixel only a little lighter or darker than the
  block's body colour, and not part of a straight engraved line, takes the body colour. The
  engraving and strong dark lines stay. Each of these groups' 12th block was only a shine and a
  frame, so it is cut.
  Their 11th block's corner nails, uneven in Chipped, are redrawn as one 2x2 rivet in each corner
  (`nails`).
- Raw iron, raw gold and raw copper blocks keep 30 of Chipped 1.18.2's 61 patterns. The 31 cut are
  the ones most like a pattern that stays.
- Groups few build with are cut down the same way, the creeper-face stamp first: lodestone to 4
  (a medallion, a frame, bricks and tiles), ancient debris, magma block, ice, packed ice and blue
  ice by half, coal, redstone and lapis blocks by a quarter, and the small plants and odd blocks
  (nether sprouts, crimson and warped roots and fungi, lily pads, cobwebs, vines, sponge, melon)
  by three quarters.
- The creeper-face stamp is cut from every group that has it (23 groups' 23rd block, and bricks' 84th).
- A vanilla block's family is one group, so the chisel turns its vanilla variants into one another
  as well as into the variants (tools/families.py): cobblestone and mossy cobblestone; stone,
  smooth stone and the stone bricks (mossy, cracked, chiseled); basalt, polished and smooth basalt;
  deepslate, cobbled and polished deepslate and its bricks, tiles and chiseled block; blackstone and
  the polished blackstone blocks; sandstone and red sandstone with their smooth, cut and chiseled
  kinds; andesite, diorite and granite with their polished kinds; tuff and its polished, brick and
  chiseled blocks; the quartz blocks; nether bricks (cracked, chiseled); prismarine and prismarine
  bricks; purpur block and pillar; end stone and end stone bricks.
- The factory scaffolds (the factory scaffold, the large one and the metal ones) are climbed as if a
  ladder hung on them: push against one to go up, sneak to hold on (the native part's scaffold-climb
  mixin).
- The transparent scaffold (Factory Block (Scaffoldtransparent)) works as scaffolding with no height
  limit: walk into it, and inside it or on top of it you stay where you are; jump to go up, sneak to go
  down. It needs no support, so it never falls, and breaks at once by hand, as scaffolding does. It is
  crafted from eight iron bars around an empty middle (4).
- The scaffolds are a group of their own: vanilla scaffolding, the transparent one, the factory
  scaffold, the large one and the fifteen metal ones chisel into one another, and into nothing
  else. A metal's blocks still chisel into its scaffold (a gold block into gold scaffolding), one
  way only, so cheap scaffolds (8 from iron bars) can't be chiselled into gold or iron blocks. Build Tweaks makes them build sideways, as vanilla
  scaffolding does.
- Copper never ages: it stays the stage it was placed at, and honeycomb doesn't wax a placed block. Every stage chisels
  into every other instead: copper, exposed, weathered and oxidized blocks, cut, chiseled and grates, with
  Chipped's and Chisel's copper. Chipped's copper used to be waxed copper; it keeps its ids, so blocks
  already placed stay, but it is named as plain copper now.

## Chipped 1.18.2

Chipped 1.18.2's blocks come in only for the vanilla blocks that Chipped 1.18.1 gave none to: iron
and the other metal blocks, raw ore blocks, the logs, stems, leaves, doors, trapdoors, ladders,
bookshelves, glazed terracotta, deepslate, tuff, calcite, amethyst and the rest. A group with 1.18.1
blocks (stone, blackstone and so on) gets none of 1.18.2's. Their textures are Chipped 1.18.2's
recoloured to Programmer Art Continuation (`jars/pa1182`, by its `Recolor.java`: each family's
lightness and colour matched to the pack's textures in CIELAB, then snapped to the pack's palette).

Chipped's blackstone and gilded blackstone are darkened into Programmer Art Continuation's
blackstone (`tools/blackstone.py`): each pixel's lightness mapped onto the pack's, in its neutral
grey, the gold left as it is. Chipped's and Chisel's basalt are brought onto the pack's basalt the
same way.

Each block behaves as its vanilla template does: it drops itself where that drops itself, and takes
the same mining tool and tool level.

## Frames

The Frame Block, Falling Frame Block, Slab, Stairs, Slope, Edged Slope (a slope that turns corners,
as stairs do), Wall, Fence, Fence Gate, Door, Trapdoor, Pane, Carpet, Ladder, Button, Pressure
Plate, Layered Block, Bed, Chest (a chest's 27 slots) and Daylight Detector (powered by the sky, as
vanilla's), and the Illusion Block. Each shape but the slopes and the Falling Frame Block has an
illusion twin too, the same frame with the illusion's look while empty. Right-click a frame with a block
to fill it with that block's look (a door or a bed takes it on both halves); right-click it with the hammer
to take the block back out. A broken frame drops the block put in it. The frames keep their
template's shape and behaviour: a door opens, a fence joins. The recipes are Block Carpentry's.

## Item Trash Can

As Trash Cans' own: one slot that everything goes into (hoppers, pipes and shift-clicks from your
inventory), with a row of nine filter cells above it and a Whitelist/Blacklist switch. Whatever
passes the filter is gone the next tick; it takes nothing out. Click a filter cell with an item to
set it (the item stays in your hand) or with an empty hand to clear it. On a blacklist (the
default; an empty one bins everything) it bins all but the filter's items; on a whitelist, only
them. Something the filter spares stays in the slot until you take it out. Trash Cans' recipe, with
stone, cobblestone (or blackstone or cobbled deepslate) and a chest. Its list of deleted items and
the other cans are left out.

## Furniture

443 of Refurbished's blocks, each kind (chairs, tables, sofas, kitchen sinks, fridges, lamps...) a
chisel group of its own in the Furniture tab. Each is crafted from what Refurbished's workbench takes
for it, scaled down to one crafting grid, shapeless.

Only these work:

- **Seats**: right-click a chair, stool or sofa with an empty hand to sit on it; sneak to get up.
- **Sinks**: a kitchen sink or basin fills a bucket or glass bottle with water.
- **Tables**: a table joins the tables beside it.

The rest are for looks: drawers, fridges, ovens, lamps and the others hold nothing and do
nothing. Fences, gates, light switches and lamps behave as vanilla's fence, gate, lever and redstone
lamp. Baths are left out: each is two blocks long.

## Left out

403 of Chisel's variants: 274 whose textures are not in its jar (Emboss, Indent, Large Ornate and
Marker variants, thin wood, uncoloured concrete, leaves, mazestone and others), 128 drawn over
vanilla textures (lavastone, waterstone, bookshelves), and the futura circuitplate. `report.json`
lists them.

## Two parts

Install both:

| Part | Id | What |
|---|---|---|
| Assets (`.hmod`) | `block_variety` | The blocks, items, models, textures, loot, tags and recipes |
| Native (`.hmod`) | `block_variety_native` | The chisel, the frames, the trash can and the furniture's seats, sinks and tables |

## Building

`gen.py` writes the content mod from the unpacked original jars and vanilla 26.3's data:

```
python3 -I gen.py <Chipped 1.18.1 jar> <Chisel jar> <vanilla 26.3 data> content <Block Carpentry jar> <Trash Cans jar> <Chipped 1.18.2 jar> jars/pa1182 <Refurbished jar>
cd content && cargo horizon-mod build
cd ../native-sdk && cargo horizon-mod build
```

It also writes `native-sdk/src/groups.rs` (the groups, frames and itemless blocks), `names.rs` and
`furniture_ids.rs` (the seats, sinks and tables). `tools/furniture.py` makes the furniture.
`native-sdk/` is the native part as a Horizon SDK project (its `.horizon/sdk` not in the
repository); `native/` is the older mixin crate it was ported from. `tools/png.py`
reads and writes the PNGs it flattens Chisel's layered textures with.

## Credits

- Chipped: Terrarium
- Chisel: the Chisel team
- Block Carpentry: PianoManu
- Trash Cans: SuperMartijn642
- MrCrayfish's Furniture Mod: Refurbished: MrCrayfish, used with his permission (its code is MIT;
  its art, all rights reserved, is his)
- Horizon port: mxpbxb
