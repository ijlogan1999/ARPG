"""constants.json, progression.json, keybinds.json"""
from common import *

def build_constants():
    m = copy.deepcopy(MECH)
    attrs = m["attributes"]
    per_point = {a: [dict(x) for x in attrs["per_point"][a]] for a in ATTRS}
    for a in ATTRS:
        for x in per_point[a]:
            use_stat(x["stat"], "constants.attributes")
    sanity = m["sanity"]
    # D27: unseen fade only after 5 s out of combat
    sanity["unseen"]["fade_out_delay"] = 5.0
    sanity["unseen"]["fade_requires_out_of_combat"] = True
    sanity["unseen"]["fade_requires_sanity_above_threshold"] = True
    # D26: breakdown 3 s no control, enemies deal 50% less damage to the player during it
    sanity["breakdown"]["duration"] = 3.0
    sanity["breakdown"]["enemy_damage_to_player_less_pct"] = 50
    dist = sanity.pop("distortion_defaults")
    sanity["distortion_levels"] = [dict(level=int(k), **v) for k, v in sorted(dist.items(), key=lambda kv: int(kv[0]))]
    # D30: freeze and shock are player-inflicted only in Act I
    for aid, a in m["ailments"]["types"].items():
        a["enemies_can_inflict"] = aid not in ("freeze", "shock")
    # D22 dodge: no stamina, 0.5 s cooldown; key comes from keybinds.json
    dodge = m["movement"]["dodge"]
    assert dodge["cooldown"] == 0.5 and dodge["stamina"] is False
    dodge.pop("key")
    dodge["keybind_action"] = "dodge"
    # D24 block cap 50
    assert m["player_base"]["block_cap_pct"] == 50
    tonics = m["tonics"]
    tonics.pop("keys")
    tonics.pop("defaults")
    tonics["keybind_actions"] = ["tonic_1", "tonic_2"]
    tonics["sanity_tonic_base"] = "base_tonic_laudanum"  # D25
    death = m["death"]
    death["xp_loss_pct_by_act"] = [0, 5, 10]  # D23
    death["respawn_sanity"] = death["on_respawn"].pop("sanity_set_to")
    out = OrderedDict()
    out["version"] = 1
    out["units"] = m["meta"]["units"]
    out["modifier_kinds"] = m["modifier_kinds"]
    out["damage_types"] = DAMAGE_TYPES
    out["conversion_order"] = m["conversion_order"]
    out["damage_tags"] = m["damage_tags"]
    out["ailment_ids"] = AILMENTS
    out["sanity_state_ids"] = SANITY_STATES
    out["item_rarities"] = ITEM_RARITIES
    out["monster_rarities"] = MONSTER_RARITIES
    out["equipment_slots"] = SLOTS
    out["attributes"] = {"ids": ATTRS, "per_point": per_point,
                         "growth_source": "classes.json attributes_per_level (D28: +3 primary / +1 others)"}
    out["player_base"] = m["player_base"]
    out["damage"] = m["damage"]
    out["crit"] = m["crit"]
    out["ailments"] = m["ailments"]
    out["sanity"] = sanity
    out["movement"] = m["movement"]
    out["feedback"] = m["feedback"]
    out["stagger"] = m["stagger"]
    out["camera"] = m["camera"]
    out["combat_state"] = m["combat_state"]
    out["ttk_targets"] = m["ttk_targets"]
    out["tonics"] = tonics
    out["death"] = death
    out["inventory"] = {"grid": {"w": 12, "h": 5}, "stash_tab_grid": {"w": 12, "h": 12},
                        "other_grid_sizes": IT["other_grid_sizes"], "currency": "dollars", "currency_symbol": "$",
                        "gold_formula": IT["drop_rules"]["gold"]["formula"],
                        "gold_autopickup_radius_m": IT["drop_rules"]["pickup"]["gold_autopickup_radius_m"]}
    out["identification"] = {k: v for k, v in IT["identification"].items() if k not in ("methods",)}
    out["identification"]["identify_reagent"] = "reag_loupe"
    out["respec"] = {"constellation_free_in_town": True, "rites_free_out_of_combat": True,
                     "out_of_combat_radius_m": 15}
    out["flavor_strings"] = {
        "safe_haven_lit": "The flame catches. For a moment, the humming stops.",
        "waypoint_attuned": "The brass needle shivers, then points out to sea.",
        "breakdown_caption": "You are standing at the water's edge. You do not remember walking here.",
        "breakdown_recover": "Salt on your tongue. Lamplight. Your own name, said by your own mouth.",
        "unique_dropped": "Something here is looking at you.",
        "tonic": "Laudanum, gin and something Mrs. Rook won't name. Drink."}
    FILES["constants.json"] = out
    sch = infer(out)
    sch["properties"]["attributes"]["properties"]["per_point"] = Obj({a: Arr(C("mod")) for a in ATTRS})
    schema_file("constants", "Global mechanics constants", sch,
                desc="Formula coefficients and tuning numbers from MECHANICS.md. Shape is fixed (every key required); "
                     "formula strings are documentation for programmers, the numbers beside them are authoritative.")

def build_progression():
    L = MECH["leveling"]; ms = MECH["monster_scaling"]
    xp = L["xp_to_next_1_99"]
    rows, total = [], 0
    for lvl in range(1, 101):
        nxt = xp.get(str(lvl), 0) if lvl < 100 else 0
        rows.append({"level": lvl, "xp_to_next": nxt, "total_xp": total})
        total += nxt
    # sanity check against the formula
    for lvl in range(1, 100):
        f = round_to(52 * lvl ** 2 * 1.04 ** (lvl - 1))
        assert abs(f - xp[str(lvl)]) <= 5, (lvl, f, xp[str(lvl)])
    mon = []
    for lvl in range(1, 101):
        life = 20 * 1.16 ** (min(lvl, 20) - 1) * 1.08 ** max(lvl - 20, 0)
        dmg = 6 * 1.12 ** (min(lvl, 20) - 1) * 1.06 ** max(lvl - 20, 0)
        mxp = max(1, round(5 * lvl ** 1.15 * 1.035 ** (lvl - 1)))
        mon.append({"level": lvl, "life": round(life, 1), "damage": round(dmg, 1), "accuracy": 30 + 12 * lvl,
                    "armour_ref": 10 + 8 * lvl, "xp": mxp, "ailment_threshold": round(life, 1)})
    for r in ms["table_1_15"]:
        row = mon[r["level"] - 1]
        assert abs(row["life"] - r["monster_life"]) < 0.11 and row["xp"] == r["monster_xp"], (row, r)
    rar = []
    en = EN["rarity"]
    for rid in MONSTER_RARITIES:
        x = OrderedDict(id=rid)
        x.update(ms["rarity"][rid])
        e = en.get(rid, {})
        mods = e.get("mods", 0)
        if rid == "rare":
            mn, mx = 2, 3
        elif rid in ("unique", "boss"):
            mn = mx = 0
        else:
            mn = mx = int(mods)
        x["random_mods_min"], x["random_mods_max"] = mn, mx
        x["size_scale"] = e.get("size_scale", 1.0)
        x["windup_mult"] = e.get("windup_mult", 1.0)
        x["rim_light"] = e.get("rim_light", "")
        rar.append(x)
    note("enemies", "Monster rarity item quantity/rarity bonuses: Items' loot tables (loot_tables.json) are authoritative; Enemies' rarity.item_quantity_pct/item_rarity_pct (e.g. magic +60%/+30%) were dropped to avoid double counting.")
    out = OrderedDict(version=1,
        level_cap_slice=L["level_cap_slice"], level_cap_system=L["level_cap_system"],
        xp_formula=L["xp_to_next_formula"], monster_xp_formula=L["monster_xp_formula"],
        level_penalty={"formula": L["level_penalty_formula"], "safe_base": 3, "safe_per_levels": 16,
                       "exponent_inner": 2.5, "exponent_outer": 1.5, "min_mult": 0.01},
        unseen_xp_more_pct=MECH["sanity"]["unseen"]["xp_more_pct"],
        quest_xp_pct_of_level={"main": 15, "side": 10},
        passive_points={"per_level_after_1": 1, "from_quests": 2, "total_at_slice_cap": 16},
        death_xp_loss_pct_by_act=[0, 5, 10],
        xp_table=rows, monster_scaling=mon, monster_rarities=rar,
        rare_monster_name_parts=EN["rarity"]["rare_name_parts"],
        pack_rules={"magic_pack_max_members": 4, "rare_escort_leash_m": 12,
                    "magic_pack_chance_pct_by_zone": {"z01_rail_cut": 0, "z02_saltworks": 8, "z02b_lighthouse": 10, "z03_hollow_fields": 12, "z04_st_brine": 15, "z05_cistern": 18},
                    "rare_pack_chance_pct_by_zone": {"z01_rail_cut": 0, "z02_saltworks": 3, "z02b_lighthouse": 4, "z03_hollow_fields": 5, "z04_st_brine": 6, "z05_cistern": 7}})
    FILES["progression.json"] = out
    row_xp = Obj({"level": Int(mn=1, mx=100), "xp_to_next": Int("XP needed for the next level (0 at 100).", mn=0),
                  "total_xp": Int("Cumulative XP at the start of this level.", mn=0)})
    row_mon = Obj({"level": Int(mn=1, mx=100), "life": Num("Base life of a 1.0x archetype normal monster.", xmin=0),
                   "damage": Num("Average hit of a 1.0x archetype attack.", xmin=0), "accuracy": Num(mn=0),
                   "armour_ref": Num(mn=0), "xp": Int(mn=1), "ailment_threshold": Num(xmin=0)})
    rr = {"id": Id("monster_rarity")}
    for k, v in rar[0].items():
        if k != "id":
            rr[k] = Str() if isinstance(v, str) else Num(mn=0)
    zone_pct = Obj({z: Num(mn=0, mx=100) for z in out["pack_rules"]["magic_pack_chance_pct_by_zone"]})
    schema_file("progression", "Levelling and monster scaling", Obj({
        "version": Int(), "level_cap_slice": Int(mn=1, mx=100), "level_cap_system": Int(mn=1, mx=100),
        "xp_formula": Str(), "monster_xp_formula": Str(), "level_penalty": infer(out["level_penalty"]),
        "unseen_xp_more_pct": Num(mn=0), "quest_xp_pct_of_level": Obj({"main": Num(mn=0), "side": Num(mn=0)}, desc="D72"),
        "passive_points": infer(out["passive_points"]), "death_xp_loss_pct_by_act": Arr(Num(mn=0, mx=100)),
        "xp_table": Arr(row_xp, "Rows for levels 1..100 in order.", min_items=100, max_items=100),
        "monster_scaling": Arr(row_mon, "Rows for monster levels 1..100.", min_items=100, max_items=100),
        "monster_rarities": Arr(Obj(rr), "Per monster rarity multipliers (normal, magic, rare, unique, boss)."),
        "rare_monster_name_parts": Obj({"prefix": Arr(Str(), min_items=1), "suffix": Arr(Str(), min_items=1)}),
        "pack_rules": Obj({"magic_pack_max_members": Int(mn=1), "rare_escort_leash_m": Num(mn=0),
                           "magic_pack_chance_pct_by_zone": zone_pct, "rare_pack_chance_pct_by_zone": zone_pct}),
    }))
    DOCS["progression"] = ("Monster stats = `monster_scaling[level]` x `monster_rarities[rarity]` x the enemy's archetype "
                           "`life_mult` / `damage_mult` / `xp_mult` (enemies.json). Zone-keyed objects in `pack_rules` use zone ids as keys "
                           "(closed set, validated).")

KEYS = [
    # id, name, group, primary, secondary
    ("move_up", "Move up", "movement", "<Keyboard>/w", "<Keyboard>/upArrow"),
    ("move_left", "Move left", "movement", "<Keyboard>/a", "<Keyboard>/leftArrow"),
    ("move_down", "Move down", "movement", "<Keyboard>/s", "<Keyboard>/downArrow"),
    ("move_right", "Move right", "movement", "<Keyboard>/d", "<Keyboard>/rightArrow"),
    ("dodge", "Dodge roll", "movement", "<Keyboard>/space", None),
    ("rite_slot_1", "Rite slot 1", "skills", "<Mouse>/leftButton", None),
    ("rite_slot_2", "Rite slot 2", "skills", "<Mouse>/rightButton", None),
    ("rite_slot_3", "Rite slot 3", "skills", "<Keyboard>/q", None),
    ("rite_slot_4", "Rite slot 4", "skills", "<Keyboard>/e", None),
    ("rite_slot_5", "Rite slot 5", "skills", "<Keyboard>/r", None),
    ("rite_slot_6", "Rite slot 6", "skills", "<Keyboard>/f", None),
    ("class_action", "Class action", "skills", "<Keyboard>/t", None),
    ("tonic_1", "Tonic 1", "tonics", "<Keyboard>/1", None),
    ("tonic_2", "Tonic 2", "tonics", "<Keyboard>/2", None),
    ("interact", "Interact / pick up", "interface", "<Keyboard>/g", None),
    ("show_labels", "Show item labels (hold)", "interface", "<Keyboard>/leftAlt", None),
    ("inventory", "Inventory", "interface", "<Keyboard>/i", None),
    ("character", "Character sheet", "interface", "<Keyboard>/c", None),
    ("rite_panel", "Rite panel", "interface", "<Keyboard>/k", None),
    ("constellation", "Constellation", "interface", "<Keyboard>/p", None),
    ("journal", "Journal / quests", "interface", "<Keyboard>/j", None),
    ("map_overlay", "Map overlay", "interface", "<Keyboard>/tab", "<Keyboard>/m"),
    ("minimap_zoom_in", "Minimap zoom in", "interface", "<Keyboard>/equals", None),
    ("minimap_zoom_out", "Minimap zoom out", "interface", "<Keyboard>/minus", None),
    ("combat_log", "Chat / combat log", "interface", "<Keyboard>/l", None),
    ("pause", "Pause / back", "interface", "<Keyboard>/escape", None),
    ("screenshot", "Screenshot", "interface", "<Keyboard>/f12", None),
    ("toggle_hud", "Toggle HUD", "interface", "<Keyboard>/ctrl+<Keyboard>/h", None),
]

def build_keybinds():
    acts = []
    for i, n, g, p, s in KEYS:
        a = OrderedDict(id=i, name=n, group=g, primary=p, secondary=s, rebindable=True)
        if i.startswith("rite_slot_"):
            a["rite_slot"] = int(i[-1])
        if i.startswith("tonic_"):
            a["tonic_slot"] = int(i[-1])
        acts.append(a)
    FILES["keybinds.json"] = OrderedDict(version=1,
        binding_format="Unity Input System control path; a modifier chord is written '<Keyboard>/ctrl+<Keyboard>/h'.",
        actions=acts)
    note("controls", "Tonic keys: 1 and 2 only (mechanics/items have 2 tonic slots, D10 says 1-2); UI_SPEC's 'Tonics 1-4' should shrink to 2 slots.")
    note("controls", "Map: Tab is the primary map-overlay key and M the secondary binding of the same action (task list asked for both M and Tab).")
    schema_file("keybinds", "Default key bindings", Obj({
        "version": Int(), "binding_format": Str(),
        "actions": Arr(Obj({
            "id": Id("action"), "name": Str(min_len=1), "group": Str(enum=["movement", "skills", "tonics", "interface"]),
            "primary": Str("Input System control path.", pattern="^<(Keyboard|Mouse)>/"),
            "secondary": Str(pattern="^<(Keyboard|Mouse)>/") | {"type": ["string", "null"]},
            "rebindable": Bool(), "rite_slot": Int(mn=1, mx=6), "tonic_slot": Int(mn=1, mx=2)},
            opt=["rite_slot", "tonic_slot"]), min_items=1)}))
    DOCS["keybinds"] = "D10: WASD moves; Rite slots are LMB, RMB, Q, E, R, F; the class signature action is T; dodge is Space. All rebindable."
