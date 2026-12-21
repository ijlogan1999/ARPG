"""zones.json, quests.json, npcs.json, lore_pickups.json, dialogue/*.json"""
from common import *
import glob
from b_world import SPEAKER_REMAP, CHEST_MAP

FLAVOR = open(REPO + "/design/lore/FLAVOR.md", encoding="utf-8").read()

def rich(s):
    s = re.sub(r"~~(.+?)~~", r"<s>\1</s>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", s)
    return s

def parse_zone_cards():
    sec = FLAVOR.split("## 1. Zone entry text")[1].split("## 2.")[0]
    out = {}
    for m in re.finditer(r"### `(z[0-9a-z_]+)` — (.+?)\n\*(.+?)\*\n(.+?)\n(?=\n|$)", sec, re.S):
        out[m.group(1)] = {"title": m.group(2).strip(), "subtitle": m.group(3).strip(), "text": m.group(4).strip()}
    assert len(out) == 7, out.keys()
    return out

def parse_lore():
    sec = FLAVOR.split("## 2. Lore pickups")[1].split("## 3.")[0]
    out = []
    blocks = re.split(r"\n### ", sec)[1:]
    for b in blocks:
        head, rest = b.split("\n", 1)
        m = re.match(r"`(lore_[a-z_]+)` — (.+)$", head.strip())
        lid, title = m.group(1), m.group(2)
        sanity = "[Sanity]" in title
        title = title.replace("**[Sanity]**", "").strip()
        zm = re.search(r"\*\*Zone:\*\* `(z[0-9a-z_]+)`(?:,|\s)?\s*(.*)", rest)
        zone, spot = zm.group(1), zm.group(2).strip()
        lines = [l[1:].lstrip() if l.startswith(">") else None for l in rest.split("\n")]
        text_lines = []
        for l in rest.split("\n"):
            if l.startswith(">"):
                text_lines.append(l[1:].strip())
        text = "\n".join(text_lines).strip()
        out.append(OrderedDict(id=lid, title=title, zone=zone, spot=rich(spot), sanity_cost=5 if sanity else 0, text=rich(text)))
    assert len(out) == 19, len(out)
    return out

LORE_SLOTS = {  # zone slot -> lore id (None = spare slot)
    "lore_z01_01": "lore_conductors_watch", "lore_z01_02": "lore_gibbet_broadside",
    "lore_z00_01": "lore_rook_ledger",
    "lore_z02_01": "lore_cannery_notice", "lore_z02_02": "lore_harbourmaster_log", "lore_z02_03": "lore_casebook_excerpt",
    "lore_z02b_01": "lore_lowe_journal",
    "lore_z03_01": "lore_voss_field_notes", "lore_z03_02": "lore_county_extension_report", "lore_z03_03": "lore_jonas_to_ada", "lore_z03_04": None,
    "lore_z04_01": "lore_parish_bulletin", "lore_z04_02": "lore_eben_coffins_note", "lore_z04_03": None,
    "lore_z04_04": "lore_undercroft_scratchings", "lore_z04_05": "lore_crane_sermon_book",
    "lore_z05_01": "lore_hearers_hymnal", "lore_z05_02": "lore_whitcombe_cylinder",
}

def pos(x):
    return OrderedDict(submap=x["submap"], cell=x["cell"], pos_m=x["pos_m"])

def build_zones():
    cards = parse_zone_cards()
    pr = FILES["progression.json"]["pack_rules"]
    zones = []
    wp_rename = {("z05_cistern", "wp_cistern_stair"): "wp_cistern_descent"}
    for z in ZN["zones"]:
        zid = z["id"]
        c = cards[zid]
        o = OrderedDict(id=zid, name=z["name"], type=z["type"], level_range=z["level_range"], optional=z.get("optional", False),
                        entry_title=c["title"], entry_subtitle=c["subtitle"], entry_text=c["text"],
                        purpose=z["purpose"], critical_path=z["critical_path"], lighting=z["lighting"], ambience=z["ambience"],
                        est_minutes=z["est_minutes"],
                        magic_pack_chance_pct=pr["magic_pack_chance_pct_by_zone"].get(zid, 0),
                        rare_pack_chance_pct=pr["rare_pack_chance_pct_by_zone"].get(zid, 0),
                        enemy_pool=z["enemy_pool"], unseen=z["unseen"], random_packs=z["random_packs"])
        o["waypoints"] = [OrderedDict(id=wp_rename.get((zid, w["id"]), w["id"]), desc=w["desc"], **pos(w)) for w in z["waypoints"]]
        o["havens"] = [OrderedDict(id=h["id"], **pos(h)) for h in z["havens"]]
        o["exits"] = [OrderedDict(to=e["to"], label=e["label"], unlock=e.get("unlock"), **pos(e)) for e in z["exits"]]
        o["entrances"] = [OrderedDict(**{"from": None if e["from"] == "new_game" else e["from"]}, label=e["label"], **pos(e)) for e in z["entrances"]]
        o["submaps"] = [OrderedDict(id=s["id"], cell_m=s["cell_m"], width_cells=s["width_cells"], height_cells=s["height_cells"],
                                    size_m=s["size_m"], note=s.get("note", "") or z.get("submap_notes", {}).get(s["id"], ""),
                                    layout_ascii=s["layout_ascii"]) for s in z["map_submaps"]]
        def pack(p, elite):
            q = OrderedDict(id=p["id"], template=p["template"], **pos(p), monster_level=p["monster_level"])
            if not elite:
                q["magic_chance_pct"] = p["magic_chance_pct"]; q["rare_chance_pct"] = p["rare_chance_pct"]
            q["note"] = p.get("note", "") or ZN["zones"][0].get("pack_notes", {}).get("x", "")
            pn = z.get("pack_notes", {}).get(p["id"].split("_")[-1], "")
            if pn and not q["note"]:
                q["note"] = pn
            return q
        o["fixed_packs"] = [pack(p, False) for p in z["fixed_packs"]]
        o["elite_packs"] = [pack(p, True) for p in z["elite_packs"]]
        o["bosses"] = [OrderedDict(enemy=b["enemy"], **pos(b)) for b in z["boss_arena"]]
        chests = []
        for ch in z["chests"]:
            t = CHEST_MAP[ch["type"]]
            if "reliquary" in ch["desc"]:
                t = "chest_reliquary"
            if ch["id"] == "z01_chest_01":
                t = "chest_tutorial_footlocker"
            chests.append(OrderedDict(id=ch["id"], loot_table=t, desc=ch["desc"], **pos(ch)))
        o["chests"] = chests
        o["secrets"] = [OrderedDict(id=s["id"], loot_table="chest_footlocker", desc=s["desc"], **pos(s)) for s in z["secrets"]]
        o["lore"] = [OrderedDict(id=l["id"], lore_id=LORE_SLOTS[l["id"]], **pos(l)) for l in z["lore"]]
        if zid == "z00_marrow_harbor":
            pell = next(n for n in z["npcs"] if n["id"] == "npc_pell")
            o["lore"].append(OrderedDict(id="lore_z00_02", lore_id="lore_pells_price_list", **pos(pell)))
        qm = []
        for q in z["quest_markers"]:
            objs = re.findall(r"obj_[a-z0-9_]+", q["objective"].split(":")[0])
            qm.append(OrderedDict(id=q["id"], objectives=objs, desc=q["objective"].split(":", 1)[1].strip(), **pos(q)))
        o["quest_markers"] = qm
        o["unseen_points"] = [OrderedDict(id=u["id"], enemies=u["enemies"], **pos(u)) for u in z["unseen_points"]]
        o["stairs"] = [OrderedDict(dir=s["dir"], **pos(s)) for s in z["stairs"]]
        if "npcs" in z:
            o["hub_npcs"] = []
            for n in z["npcs"]:
                if n["id"].startswith("obj_"):
                    o["stash"] = OrderedDict(marker=n["marker"], **pos(n))
                    continue
                nid = {"npc_pell": "npc_ozias_pell"}.get(n["id"], n["id"])
                o["hub_npcs"].append(OrderedDict(npc=nid, role=n["role"], place=n["place"], marker=n["marker"], **pos(n)))
            o["services"] = z["services"]
        zones.append(o)
    templates = []
    for tid, t in ZN["pack_templates"].items():
        x = OrderedDict(id=tid, rare_leader=t.get("rare"), members=[{"enemy": m["enemy"], "count": m["count"]} for m in t["members"]],
                        text=t["members_text"])
        if t.get("note"):
            x["note"] = t["note"]
        templates.append(x)
    FILES["zones.json"] = OrderedDict(version=1, cell_m=ZN["cell_m"], legend=[{"symbol": k, "meaning": v} for k, v in ZN["legend"].items()],
                                      pack_templates=templates, pacing=ZN["pacing"], zones=zones)
    note("levels", "Duplicate waypoint id wp_cistern_stair (z04 and z05): z05's copy renamed wp_cistern_descent.")
    note("levels", "Lore slots assigned to FLAVOR pickups in slot order; spare slots lore_z03_04 and lore_z04_03 left empty (lore_id null). Added lore_z00_02 at Pell's counter for lore_pells_price_list. lore_whitcombes_letter is given in the intro (no slot); lore_rumrunner_manifest has no z02b slot yet - Level Design to add one on the causeway wreck and re-check positions vs FLAVOR's suggested spots.")
    note("levels", "Hub NPC 'npc_pell' renamed npc_ozias_pell (Lore id). Quest markers' objective text parsed into objectives[] (obj ids).")
    P = lambda: OrderedDict(submap=Ref("submap"), cell=C("cell"), pos_m=C("vec2"))
    def withpos(d, opt=None):
        d = OrderedDict(d); d.update(P()); return Obj(d, opt=opt)
    zs = Obj({
        "id": Id("zone", prefix="z"), "name": Str(min_len=1), "type": Str(enum=["hub", "combat", "boss"]),
        "level_range": C("range2"), "optional": Bool(), "entry_title": Str(), "entry_subtitle": Str(), "entry_text": Str(),
        "purpose": Str(), "critical_path": Str(), "lighting": Str(), "ambience": Str(), "est_minutes": Num(mn=0),
        "magic_pack_chance_pct": Num(mn=0, mx=100), "rare_pack_chance_pct": Num(mn=0, mx=100),
        "enemy_pool": Arr(Ref("enemy")), "unseen": Arr(Ref("enemy")),
        "random_packs": Obj({"count": Int(mn=0), "pool": Arr(Ref("pack_template"))}),
        "waypoints": Arr(withpos({"id": Id("waypoint", prefix="wp_"), "desc": Str()})),
        "havens": Arr(withpos({"id": Id("haven", prefix="haven_")})),
        "exits": Arr(withpos({"to": Ref("zone"), "label": Str(), "unlock": Str("Unlock condition (quest state / flag text).") | {"type": ["string", "null"]}})),
        "entrances": Arr(withpos({"from": Ref("zone", "Zone the player arrives from; null = new game start.", nullable=True), "label": Str()})),
        "submaps": Arr(Obj({"id": Id("submap"), "cell_m": Num(xmin=0), "width_cells": Int(mn=1), "height_cells": Int(mn=1),
                            "size_m": C("vec2"), "note": Str(), "layout_ascii": Arr(Str(), min_items=1)}), min_items=1),
        "fixed_packs": Arr(withpos({"id": Id("pack"), "template": Ref("pack_template"), "monster_level": Int(mn=1, mx=100),
                                    "magic_chance_pct": Num(mn=0, mx=100), "rare_chance_pct": Num(mn=0, mx=100), "note": Str()})),
        "elite_packs": Arr(withpos({"id": Id("pack"), "template": Ref("pack_template"), "monster_level": Int(mn=1, mx=100), "note": Str()})),
        "bosses": Arr(withpos({"enemy": Ref("enemy")})),
        "chests": Arr(withpos({"id": Id("chest"), "loot_table": Ref("loot_table"), "desc": Str()})),
        "secrets": Arr(withpos({"id": Id("secret"), "loot_table": Ref("loot_table"), "desc": Str()})),
        "lore": Arr(withpos({"id": Id("lore_slot"), "lore_id": Ref("lore", nullable=True)})),
        "quest_markers": Arr(withpos({"id": Id("quest_marker"), "objectives": Arr(Ref("objective"), min_items=1), "desc": Str()})),
        "unseen_points": Arr(withpos({"id": Id("unseen_point"), "enemies": Arr(Ref("enemy"), min_items=1)})),
        "stairs": Arr(withpos({"dir": Str(enum=["up", "down"])})),
        "hub_npcs": Arr(withpos({"npc": Ref("npc"), "role": Str(), "place": Str(), "marker": Str()})),
        "stash": withpos({"marker": Str()}), "services": infer(next(z["services"] for z in ZN["zones"] if "services" in z))},
        opt=["hub_npcs", "stash", "services"])
    schema_file("zones", "Zones (Act I)", Obj({"version": Int(), "cell_m": Num(xmin=0),
        "legend": Arr(Obj({"symbol": Str(), "meaning": Str()})),
        "pack_templates": Arr(Obj({"id": Id("pack_template"), "rare_leader": Ref("enemy", nullable=True),
                                   "members": Arr(Obj({"enemy": Ref("enemy"), "count": C("range2")}), min_items=1),
                                   "text": Str(), "note": Str()}, opt=["note"]), min_items=1),
        "pacing": infer(ZN["pacing"]), "zones": Arr(zs, min_items=1)}))
    DOCS["zones"] = ("Positions: `pos_m` = [x, z] metres from the submap's south-west corner (x east, z north); `cell` = [col, row] with row 0 at the north edge; "
                     "4 m cells. `layout_ascii` uses the legend symbols. Every pack/chest/lore/marker carries the submap it sits on.")

def build_npcs():
    txt = open(REPO + "/design/lore/NPCS.md", encoding="utf-8").read()
    npcs = []
    for m in re.finditer(r"## (npc_[a-z_]+) — (.+?)\n- \*\*Location:\*\* (.+?)\*\*Role:\*\* (.+?)\n(.*?)(?=\n## |\Z)", txt, re.S):
        nid, full, loc, role, body = m.groups()
        name, _, title = full.partition(", ")
        zones = list(dict.fromkeys(re.findall(r"`(z[0-9a-z_]+)`", loc)))
        voice = re.search(r"\*\*Voice:\*\* (.+)", body)
        npcs.append(OrderedDict(id=nid, name=name.strip(), title=title.strip(), zones=zones, role=role.strip().rstrip("."),
                                enemy=None, voice=voice.group(1).strip() if voice else ""))
    for n in npcs:
        if n["id"] == "npc_josiah_crane":
            n["enemy"] = "enemy_boss_tide_bishop"
    npcs.append(OrderedDict(id="npc_eben_coffin", name="Eben Coffin", title="Sexton of St. Brendan's (Tidebound)", zones=["z04_st_brine"],
                            role="Scripted non-hostile Tidebound in the front pew; holds the Sexton's Key (quest_m04)", enemy=None,
                            voice="Elderly North Shore man under the Hymn; few words."))
    FILES["npcs.json"] = OrderedDict(version=1, special_speakers=["player", "narrator", "whisper"], npcs=npcs)
    note("lore", "Speaker enemy_eben_coffin became npc_eben_coffin (new npcs.json entry: scripted, non-hostile, no enemy stats). Speakers enemy_orchard_father / enemy_lantern_deacon / enemy_nell_greeley remapped to the Enemies ids enemy_mini_orchard_father / enemy_elite_lantern_deacon / enemy_named_nell_greeley.")
    schema_file("npcs", "Story characters", Obj({"version": Int(), "special_speakers": Arr(Str(enum=["player", "narrator", "whisper"])),
        "npcs": Arr(Obj({"id": Id("npc", prefix="npc_"), "name": Str(min_len=1), "title": Str(), "zones": Arr(Ref("zone")),
                         "role": Str(), "enemy": Ref("enemy", "Combat stats when this character is fought.", nullable=True), "voice": Str()}), min_items=1)}))

QUESTS = [
 ("quest_m01_dead_mans_letter", "A Dead Man's Letter", "main", "npc_hollis_marsh", ["z01_rail_cut", "z00_marrow_harbor"], [], [],
  [("obj_m01_survive_train", "Escape the stalled train."), ("obj_m01_find_marsh", "Find whoever was meant to meet you."),
   ("obj_m01_reach_town", "Reach Marrow Harbor."), ("obj_m01_speak_rook", "Speak to the proprietor of the Lamplight Hotel.")],
  {"items": [{"kind": "generated_item", "rarity": "magic", "category": "weapon", "class_appropriate": True, "count": 1}],
   "tonic_charges": 1, "unlocks": ["stash"]},
  ["flag_marsh_dead", "flag_has_surgery_key", "flag_hub_unlocked", "quest_m01_complete"], []),
 ("quest_m02_salt_and_silence", "Salt and Silence", "main", "npc_ruth_ingersoll", ["z02_saltworks"], ["quest_m01_dead_mans_letter"], [],
  [("obj_m02_reach_saltworks", "Enter the Saltworks Wharf."), ("obj_m02_light_haven", "Relight the lamp at the Harbourmaster's Office."),
   ("obj_m02_cold_house", "Find Whitcombe's surgery in the Coffin & Sons cold-house."), ("obj_m02_casebook", "Recover Whitcombe's Casebook."),
   ("obj_m02_return", "Return to Agent Ingersoll.")],
  {"items": [{"kind": "generated_item_choice", "rarity": "rare", "class_appropriate": True, "count": 3, "pick": 1},
             {"kind": "rite_choice", "rite_unlock_levels": [4, 5], "count": 1}], "unlocks": ["wp_saltworks_stair"]},
  ["flag_saltworks_haven_lit", "flag_has_casebook", "quest_m02_complete"], []),
 ("quest_m03_the_hollow_fields", "The Hollow Fields", "main", "npc_adelaide_voss", ["z03_hollow_fields"], ["quest_m02_salt_and_silence"], [],
  [("obj_m03_reach_farm", "Reach Thessaly Farm."), ("obj_m03_find_voss", "Find the Merrimack expedition camp."),
   ("obj_m03_plates", "Recover the spectroscope plates."), ("obj_m03_orchard_father", "Find what lives at the heart of the orchard."),
   ("obj_m03_shard", "Take the Thessaly Shard."), ("obj_m03_return", "Return to Professor Voss.")],
  {"passive_points": 1, "passive_point_grant": "reward_passive_point_voss"},
  ["flag_hollow_haven_lit", "flag_orchard_father_dead", "flag_has_thessaly_shard", "flag_passive_point_voss", "quest_m03_complete"], []),
 ("quest_m04_the_drowned_church", "The Drowned Church", "main", "npc_ruth_ingersoll", ["z04_st_brine"], ["quest_m03_the_hollow_fields"], [],
  [("obj_m04_speak_miriam", "Speak to Miriam Coffin."), ("obj_m04_reach_church", "Enter St. Brendan-by-the-Sea."),
   ("obj_m04_light_chapel", "Relight the candles in the Lady Chapel."), ("obj_m04_sexton_key", "Recover the Sexton's Key."),
   ("obj_m04_undercroft", "Descend through the tide-door into the undercroft."), ("obj_m04_lantern_deacon", "Defeat the Lantern-Deacon."),
   ("obj_m04_sermon_book", "Read Father Crane's Sermon Book.")],
  {"unlocks": ["wp_cistern_stair"], "notes": "Guaranteed unique comes from lt_enc_lantern_deacon (first kill)."},
  ["flag_church_haven_lit", "flag_has_sexton_key", "flag_eben_named", "flag_lantern_deacon_dead", "flag_read_sermon_book", "quest_m04_complete"], []),
 ("quest_m05_the_tide_bishop", "The Tide-Bishop", "main", None, ["z05_cistern"], ["quest_m04_the_drowned_church"], [],
  [("obj_m05_descend", "Descend into the Star-Cistern."), ("obj_m05_cylinder", "(Optional) Listen to the phonograph."),
   ("obj_m05_crane", "Confront Father Josiah Crane, the Tide-Bishop."), ("obj_m05_fragment", "Silence the fragment.")],
  {"notes": "Boss loot from lt_enc_tide_bishop; completes Act I."},
  ["flag_crane_dead", "flag_fragment_silenced", "flag_act1_complete", "quest_m05_complete"], []),
 ("quest_s01_the_dark_lamp", "The Dark Lamp", "side", "npc_dutch_calloway", ["z02b_lighthouse"], [], ["quest_m02_salt_and_silence"],
  [("obj_s01_cross_causeway", "Cross the causeway to Grey Rock Light."), ("obj_s01_climb_tower", "Climb the lighthouse."),
   ("obj_s01_find_keeper", "Find the keeper."), ("obj_s01_decide_lamp", "Decide what the lamp should burn."),
   ("obj_s01_return", "Return to Dutch Calloway.")],
  {"passive_points": 1, "passive_point_grant": "reward_passive_point_lowe",
   "items": [{"kind": "unique", "unique": "uniq_keepers_prism", "count": 1}],
   "gold": [{"amount": 150, "requires_flag": "flag_lamp_clean"}, {"amount": 75, "requires_flag": "flag_lamp_hue"}]},
  ["flag_abijah_met", "flag_passive_point_lowe", "quest_s01_complete"], [["flag_lamp_clean", "flag_lamp_hue"]]),
 ("quest_s02_what_the_water_kept", "What the Water Kept", "side", "npc_tom_greeley", ["z02_saltworks"], [], ["quest_m02_salt_and_silence"],
  [("obj_s02_find_nell", "Find Nell in the flooded fish-houses."), ("obj_s02_ring", "Recover Nell's wedding ring."),
   ("obj_s02_return", "Return to Tom Greeley.")],
  {"items": [{"kind": "named_item", "name": "Grandfather Greeley's Gutting Knife", "base": "base_trench_knife", "rarity": "magic", "count": 1, "requires_flag": "flag_tom_walked"},
             {"kind": "unique", "unique": "uniq_the_ring_that_came_back", "count": 1, "requires_flag": "flag_tom_stayed"}]},
  ["flag_nell_named", "quest_s02_complete"], [["flag_tom_walked", "flag_tom_stayed"]]),
 ("quest_s03_a_song_for_ada", "A Song for Ada", "side", "npc_ada_thessaly", ["z03_hollow_fields"], [], ["quest_m03_the_hollow_fields"],
  [("obj_s03_farmhouse", "Find the Thessaly farmhouse."), ("obj_s03_music_box", "Recover the music box from the nursery."),
   ("obj_s03_return", "Return the music box to Ada.")],
  {"items": [{"kind": "named_item", "name": "Ada's Lucky Horseshoe Nail", "base": "base_silver_dollar", "rarity": "rare", "count": 1,
              "fixed_mods": [{"stat": "sanity_regen_per_sec", "kind": "flat", "value": 0.05}]}]},
  ["flag_music_box_returned", "quest_s03_complete"], [["flag_ada_told_truth", "flag_ada_told_kindly"]]),
 ("quest_s04_the_parish_register", "The Parish Register", "side", "npc_miriam_coffin", ["z04_st_brine"], [], ["quest_m04_the_drowned_church"],
  [("obj_s04_vestry", "Reach the vestry of St. Brendan's."), ("obj_s04_register", "Recover the parish register."),
   ("obj_s04_return", "Return the register to Miriam Coffin.")],
  {"permanent_mods": [{"stat": "sanity_resistance_pct", "kind": "flat", "value": 5}], "reagents_random": 3},
  ["flag_register_recovered", "quest_s04_complete"], []),
]

QUEST_ITEMS = [("qitem_whitcombes_letter", "Whitcombe's Letter", "quest_m01_dead_mans_letter"),
               ("qitem_surgery_key", "Whitcombe's Surgery Key", "quest_m01_dead_mans_letter"),
               ("qitem_casebook", "Whitcombe's Casebook", "quest_m02_salt_and_silence"),
               ("qitem_spectroscope_plates", "Spectroscope Plates", "quest_m03_the_hollow_fields"),
               ("qitem_thessaly_shard", "The Thessaly Shard", "quest_m03_the_hollow_fields"),
               ("qitem_sexton_key", "The Sexton's Key", "quest_m04_the_drowned_church"),
               ("qitem_sermon_book", "Father Crane's Sermon Book", "quest_m04_the_drowned_church"),
               ("qitem_nells_ring", "Nell's Wedding Ring", "quest_s02_what_the_water_kept"),
               ("qitem_music_box", "The Thessaly Music Box", "quest_s03_a_song_for_ada"),
               ("qitem_parish_register", "The Parish Register", "quest_s04_the_parish_register")]

def build_quests():
    qs, flags = [], OrderedDict()
    for (qid, name, typ, giver, zones, req_c, req_a, objs, rew, fl, choices) in QUESTS:
        r = OrderedDict(xp_pct_of_level=15 if typ == "main" else 10, passive_points=rew.get("passive_points", 0))
        for k in ("passive_point_grant", "items", "gold", "tonic_charges", "permanent_mods", "reagents_random", "unlocks", "notes"):
            if k in rew:
                r[k] = rew[k]
        for m in r.get("permanent_mods", []):
            use_stat(m["stat"], "quests")
        for it in r.get("items", []):
            for m in it.get("fixed_mods", []):
                use_stat(m["stat"], "quests")
        qs.append(OrderedDict(id=qid, name=name, type=typ, giver=giver, zones=zones, requires_complete=req_c, requires_active=req_a,
                              objectives=[OrderedDict(id=o, text=t, optional=t.startswith("(Optional)")) for o, t in objs],
                              rewards=r, flags_set=fl, choice_flags=choices))
        for f in fl:
            flags[f] = qid
        for grp in choices:
            for f in grp:
                flags[f] = qid
    FILES["quests.json"] = OrderedDict(version=1, states=["not_started", "active", "ready", "complete"],
        flags=[{"id": k, "quest": v} for k, v in flags.items()],
        quest_items=[{"id": i, "name": n, "quest": q} for i, n, q in QUEST_ITEMS], quests=qs)
    note("quests", "Quest XP = 15% (main) / 10% (side) of the current level's xp_to_next (D72). Passive grants: quest_m03 (reward_passive_point_voss) and quest_s01 (reward_passive_point_lowe).")
    note("quests", "quest_m02 reward adds the Skills acquisition beat: a choice of the class level-4 or level-5 Rite (the other is sold by Pell).")
    note("quests", "Small invented numbers: Dutch pays $150 (clean flame) or $75 (Hue kept); Ada's Lucky Horseshoe Nail = rare charm (base_silver_dollar) with fixed +0.05 Sanity regen/s; Miriam's blessing = permanent +5% reduced Sanity loss (max Sanity is capped at 100, so not +5 max Sanity); Tom's gutting knife = magic base_trench_knife. Tonic +1 max charge suggestion for m03 not applied (Mechanics to decide).")
    note("quests", "Prerequisites: m02-m05 chain on completion; s01/s02 need quest_m02 active (or later); s03 needs quest_m03 active; s04 needs quest_m04 active.")
    reward_item = Obj({"kind": Str(enum=["generated_item", "generated_item_choice", "unique", "named_item", "rite_choice"]),
                       "count": Int(mn=1), "pick": Int(mn=1), "rarity": Str(enum=ITEM_RARITIES),
                       "category": Str(enum=["weapon", "off_hand", "armour", "accessory"]), "class_appropriate": Bool(),
                       "unique": Ref("unique"), "name": Str(), "base": Ref("base"), "fixed_mods": Arr(C("mod")),
                       "rite_unlock_levels": Arr(Int(mn=1)), "requires_flag": Ref("flag")}, req=["kind", "count"])
    rewards = Obj({"xp_pct_of_level": Num(mn=0, mx=100), "passive_points": Int(mn=0), "passive_point_grant": Str(),
                   "items": Arr(reward_item), "gold": Arr(Obj({"amount": Num(mn=0), "requires_flag": Ref("flag")}, opt=["requires_flag"])),
                   "tonic_charges": Int(mn=0), "permanent_mods": Arr(C("mod")), "reagents_random": Int(mn=0),
                   "unlocks": Arr(Str("'stash' or a waypoint id.", ref="waypoint|unlock_feature")), "notes": Str()},
                  req=["xp_pct_of_level", "passive_points"])
    schema_file("quests", "Quests, objectives and world flags", Obj({"version": Int(),
        "states": Arr(Str(enum=["not_started", "active", "ready", "complete"])),
        "flags": Arr(Obj({"id": Id("flag"), "quest": Ref("quest")}), "World flags (booleans) and the quest that sets them."),
        "quest_items": Arr(Obj({"id": Id("quest_item", prefix="qitem_"), "name": Str(), "quest": Ref("quest")})),
        "quests": Arr(Obj({"id": Id("quest", prefix="quest_"), "name": Str(min_len=1), "type": Str(enum=["main", "side"]),
                           "giver": Ref("npc", nullable=True), "zones": Arr(Ref("zone"), min_items=1),
                           "requires_complete": Arr(Ref("quest")), "requires_active": Arr(Ref("quest"), "Any of these active or complete."),
                           "objectives": Arr(Obj({"id": Id("objective", prefix="obj_"), "text": Str(), "optional": Bool()}), min_items=1),
                           "rewards": rewards, "flags_set": Arr(Ref("flag")),
                           "choice_flags": Arr(Arr(Ref("flag"), min_items=2), "Mutually exclusive flag groups set by player choices.")}), min_items=1)}))
    DOCS["quests"] = "Quest states (dialogue conditions.state): not_started, active, ready, complete. `quest_*_complete` flags are set when the quest is turned in. Passive-point grants total 2 (CANON: 16 points at level 15)."

def build_lore():
    lore = parse_lore()
    placed = {v: k for k, v in LORE_SLOTS.items() if v}
    placed["lore_pells_price_list"] = "lore_z00_02"
    for l in lore:
        l["placement"] = "given_in_intro" if l["id"] == "lore_whitcombes_letter" else ("slot" if l["id"] in placed else "unplaced")
        l["slot"] = placed.get(l["id"])
        l["quest_item"] = {"lore_casebook_excerpt": "qitem_casebook", "lore_crane_sermon_book": "qitem_sermon_book",
                           "lore_whitcombes_letter": "qitem_whitcombes_letter"}.get(l["id"])
    FILES["lore_pickups.json"] = OrderedDict(version=1, text_markup="Unity rich text: <i>, <b>, <s>; paragraphs separated by blank lines.",
                                             forbidden_reading_sanity="constants.json sanity.drains.forbidden_reading (minor 5)", pickups=lore)
    note("lore", "Lore pickups marked [Sanity] cost the Mechanics 'minor' forbidden-reading amount (5); none use 'major' yet. Markdown emphasis converted to Unity rich-text tags.")
    schema_file("lore_pickups", "Lore pickups (readable documents)", Obj({"version": Int(), "text_markup": Str(), "forbidden_reading_sanity": Str(),
        "pickups": Arr(Obj({"id": Id("lore", prefix="lore_"), "title": Str(min_len=1), "zone": Ref("zone"), "spot": Str(),
                            "sanity_cost": Num(mn=0, mx=100), "text": Str(min_len=1),
                            "placement": Str(enum=["slot", "given_in_intro", "unplaced"]), "slot": Ref("lore_slot", nullable=True),
                            "quest_item": Ref("quest_item", nullable=True)}), min_items=1)}))

TRIGGERS = ["greeting", "stash_open", "stash_close", "shop_open", "identify", "identify_unique", "sell", "buy_from_player", "cannot_afford",
            "boss_prefight", "boss_phase_1", "boss_phase_2", "boss_phase_3", "boss_phase_2_start", "boss_phase_3_start", "boss_death",
            "player_death_boss", "miniboss_intro", "miniboss_bark", "miniboss_death", "elite_intro", "elite_bark", "elite_death",
            "eben_encounter", "nell_encounter", "enemy_bark", "enemy_idle", "enemy_death", "act1_ending", "low_sanity", "level_up",
            "item_found_unique", "item_found_rare", "low_life", "tonic", "breakdown_recover", "sanity_whisper", "hallucination_dispelled",
            "unseen_reveal", "read_forbidden", "enter_haven"]

def build_dialogue():
    scenes = []
    emotions = set()
    for f in sorted(glob.glob(REPO + "/design/dialogue/*.json")):
        d = json.load(open(f, encoding="utf-8"))
        lines = []
        for l in d["lines"]:
            o = OrderedDict(id=l["id"], speaker=SPEAKER_REMAP.get(l["speaker"], l["speaker"]), text=l["text"],
                            emotion=l["emotion"], direction=l["direction"])
            c = OrderedDict()
            for k, v in l["conditions"].items():
                if k in ("enemy", "speaker"):
                    v = SPEAKER_REMAP.get(v, v)
                c[k] = v
            o["conditions"] = c
            o["choices"] = [OrderedDict(text=ch["text"], next=ch["next"]) for ch in l.get("choices", [])]
            if "next" in l:
                o["next"] = l["next"]
            o["end"] = bool(l.get("end", False))
            o["sets_flags"] = l.get("sets_flags", [])
            emotions.add(l["emotion"])
            lines.append(o)
        FILES["dialogue/" + d["scene_id"] + ".json"] = OrderedDict(id=d["scene_id"], lines=lines)
        scenes.append(d["scene_id"])
    cond = Obj({"quest": Ref("quest"), "state": Str(enum=["not_started", "active", "ready", "complete"]),
                "objective": Ref("objective"), "class": Ref("class"), "flag": Ref("flag"), "flag_not": Ref("flag"),
                "trigger": Str(enum=TRIGGERS), "sanity_state": Str(enum=SANITY_STATES), "zone": Ref("zone"),
                "enemy": Ref("enemy"), "first_meeting": Bool()}, req=[],
               desc="All present keys must match. quest+state go together.")
    schema_file("dialogue_scene", "Dialogue scene (one file per scene under dialogue/)", Obj({
        "id": Id("scene"), "lines": Arr(Obj({
            "id": Id("line", prefix="line_"), "speaker": Ref("npc|enemy|special_speaker", "npc id, enemy id, or player / narrator / whisper."),
            "text": Str(min_len=1), "emotion": Str(enum=sorted(emotions)), "direction": Str("VO direction."),
            "conditions": cond, "choices": Arr(Obj({"text": Str(min_len=1), "next": Ref("line")})),
            "next": Ref("line"), "end": Bool(), "sets_flags": Arr(Ref("flag"))}, opt=["next"]), min_items=1)}))
    DOCS["dialogue_scene"] = ("Applies to every file in Assets/Data/dialogue/. Line ids are unique across all scenes. Lines in a matching state block play in "
                              "order unless choices/next redirect; `end` closes the conversation. Barks (`conditions.trigger`) with the same trigger form a random pool.")
