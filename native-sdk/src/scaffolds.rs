//! The scaffolds are a chisel group of their own: vanilla scaffolding, the transparent one, the
//! factory scaffold, the large one and the fifteen metal ones all chisel into one another, and into
//! nothing else. They used to stay in their own metal's group too, so 8 iron bars made 8 factory
//! scaffolds, those became gold scaffolds and those became gold blocks, 9 gold ingots each. Now no
//! group but this one holds a scaffold (`plain`).
use std::sync::LazyLock;

/// Every scaffold (the vanilla one first).
pub const SCAFFOLDS: &[&str] = &[
    "minecraft:scaffolding",
    "block_variety:chisel_technical_scaffoldtransparent",
    "block_variety:chisel_technical_scaffold",
    "block_variety:chisel_technical_new_scaffoldlarge",
    "block_variety:chisel_metals_aluminum_scaffold",
    "block_variety:chisel_metals_bronze_scaffold",
    "block_variety:chisel_metals_cobalt_scaffold",
    "block_variety:chisel_metals_copper_scaffold",
    "block_variety:chisel_metals_electrum_scaffold",
    "block_variety:chisel_metals_gold_scaffold",
    "block_variety:chisel_metals_invar_scaffold",
    "block_variety:chisel_metals_iron_scaffold",
    "block_variety:chisel_metals_lead_scaffold",
    "block_variety:chisel_metals_nickel_scaffold",
    "block_variety:chisel_metals_platinum_scaffold",
    "block_variety:chisel_metals_silver_scaffold",
    "block_variety:chisel_metals_steel_scaffold",
    "block_variety:chisel_metals_tin_scaffold",
    "block_variety:chisel_metals_uranium_scaffold",
];

/// The scaffolds' group, when `block` is a scaffold.
pub fn group(block: &str) -> Option<&'static [&'static str]> {
    SCAFFOLDS.contains(&block).then_some(SCAFFOLDS)
}

/// `groups::GROUPS` with the scaffolds taken out, in the same order.
pub static PLAIN: LazyLock<Vec<&'static [&'static str]>> = LazyLock::new(|| {
    crate::groups::GROUPS
        .iter()
        .map(|g| &*Box::leak(g.iter().copied().filter(|b| !SCAFFOLDS.contains(b)).collect::<Vec<_>>().into_boxed_slice()))
        .collect()
});

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn scaffolds_chisel_into_scaffolds_only() {
        for s in SCAFFOLDS {
            assert_eq!(crate::group_of(s), Some(SCAFFOLDS), "{s}");
        }
        for metal in ["minecraft:gold_block", "minecraft:iron_block", "minecraft:copper_block", "block_variety:chisel_metals_tin_machine"] {
            let g = crate::group_of(metal).expect(metal);
            assert!(!g.iter().any(|b| SCAFFOLDS.contains(b)), "{metal} reaches a scaffold");
        }
        // The rest of a metal's group still chisels as before.
        assert!(crate::group_of("block_variety:chisel_metals_tin_machine").unwrap().contains(&"block_variety:chisel_metals_tin_bolted"));
    }
}
