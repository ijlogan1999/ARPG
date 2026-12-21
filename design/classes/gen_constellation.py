"""Generate design/data_drafts/constellation.json (The Constellation passive tree).

Coordinates: tree units, x right, y UP (math convention). UI should flip y for screen space.
Run: python3 -I gen_constellation.py <out_json> <out_md_fragment>
"""
import json, math, sys
from collections import deque

OUT_JSON, OUT_MD = sys.argv[1], sys.argv[2]

nodes, edges = [], []
idx = {}

def S(**kw):
    return [{"stat": k, "value": v} for k, v in kw.items()]

LABEL = {
    "int_flat": "Intellect", "dex_flat": "Dexterity", "str_flat": "Strength",
    "life_flat": "Life", "life_pct": "Life", "will_flat": "Will", "will_pct": "Will",
    "will_regen_pct": "Will Regeneration", "sanity_loss_pct": "Steadied Mind",
    "spell_damage_pct": "Spell Damage", "cast_speed_pct": "Cast Speed",
    "eldritch_damage_pct": "Eldritch Damage", "crit_chance_pct": "Critical Chance",
    "crit_multi_pct": "Critical Multiplier", "minion_damage_pct": "Minion Damage",
    "minion_life_pct": "Minion Life", "curse_effect_pct": "Curse Effect",
    "curse_duration_pct": "Curse Duration", "evasion_pct": "Evasion",
    "projectile_damage_pct": "Projectile Damage", "attack_speed_pct": "Attack Speed",
    "reload_speed_pct": "Reload Speed", "trap_damage_pct": "Trap Damage",
    "trap_throw_speed_pct": "Trap Throwing Speed", "movement_speed_pct": "Movement Speed",
    "dodge_cooldown_pct": "Dodge Recovery", "fervour_gain_pct": "Fervour",
    "melee_damage_pct": "Melee Damage", "armour_pct": "Armour",
    "block_chance_pct": "Block", "life_regen_flat": "Life Regeneration",
    "physical_damage_pct": "Physical Damage", "fire_damage_pct": "Fire Damage",
    "fire_res": "Fire Resistance", "stun_duration_pct": "Stun Duration", "aoe_pct": "Area of Effect",
    "lightning_damage_pct": "Lightning Damage", "cold_damage_pct": "Cold Damage",
    "attack_damage_pct": "Attack Damage", "bleed_chance_pct": "Bleed Chance",
    "tonic_charges_pct": "Tonic Charges", "dread_chance_pct": "Dread Chance",
    "eldritch_res": "Eldritch Resistance", "light_radius_pct": "Light Radius",
    "marginalia_max_stacks": "maximum Marginalia", "stagger_pct": "Stagger dealt",
    "curse_duration_pct": "Curse Duration",
}

def pol(r, deg):
    a = math.radians(deg)
    return round(r * math.cos(a)), round(r * math.sin(a))

# Translation from authoring shorthand to Core Mechanics stat ids (design/data_drafts/mechanics.json).
# value: (mechanics_stat_id, kind, sign). kind follows mechanics modifier_kinds (flat|increased|more|override);
# for mechanics stats of kind "additive", "flat" means "add this number to the stat".
# Ids not listed pass through unchanged as kind "flat" -- these are NEW stat ids (see CONSTELLATION.md).
XLATE = {
    "int_flat": ("int", "flat", 1), "dex_flat": ("dex", "flat", 1), "str_flat": ("str", "flat", 1),
    "life_flat": ("max_life", "flat", 1), "life_pct": ("max_life", "increased", 1),
    "will_flat": ("max_will", "flat", 1), "will_pct": ("max_will", "increased", 1),
    "will_regen_pct": ("will_regen_rate_pct", "flat", 1),
    "sanity_loss_pct": ("sanity_resistance_pct", "flat", -1),
    "armour_pct": ("armour", "increased", 1), "evasion_pct": ("evasion", "increased", 1),
    "crit_multi_pct": ("crit_multiplier_pct", "flat", 1), "aoe_pct": ("area_of_effect_pct", "flat", 1),
    "fire_res": ("fire_res_pct", "flat", 1), "eldritch_res": ("eldritch_res_pct", "flat", 1),
    "dodge_cooldown_pct": ("dodge_cooldown_recovery_pct", "flat", -1),
    "stagger_pct": ("stagger_damage_pct", "flat", 1), "stagger_resist_pct": ("poise", "increased", 1),
    "tonic_charges_pct": ("tonic_charges_gained_pct", "flat", 1),
    "life_on_kill_flat": ("life_on_kill", "flat", 1), "life_regen_flat": ("life_regen_per_sec", "flat", 1),
}

def xlate(stats):
    out = []
    for s in stats:
        sid, kind, sign = XLATE.get(s["stat"], (s["stat"], "flat", 1))
        out.append({"stat": sid, "kind": kind, "value": s["value"] * sign})
    return out

def human(s):
    st, v = s["stat"], s["value"]
    if st.startswith("keystone_"):
        return None
    lab = LABEL.get(st, st)
    if st == "sanity_loss_pct":
        return f"{abs(v)}% {'reduced' if v < 0 else 'increased'} Sanity loss"
    if st == "dodge_cooldown_pct":
        return f"{abs(v)}% {'faster' if v < 0 else 'slower'} Dodge recovery"
    pct = st.endswith("_pct") or st.endswith("_res")
    return f"{'+' if v > 0 else ''}{v}{'%' if pct else ''} {lab}"

def add(nid, typ, r, deg, stats, cluster, name=None, desc="", class_start=None):
    nid = "node_" + nid
    assert nid not in idx, nid
    x, y = pol(r, deg)
    if name is None:
        name = " & ".join(LABEL[s["stat"]] for s in stats)
    if not desc:
        desc = ", ".join(h for h in (human(s) for s in stats) if h) + "."
    stats = xlate(stats)
    n = {"id": nid, "name": name, "type": typ, "x": x, "y": y, "stats": stats,
         "cluster": cluster, "class_start": class_start, "description": desc}
    idx[nid] = n
    nodes.append(n)
    return nid

def fmt(s):
    v = s["value"]
    sign = "+" if v > 0 else ""
    return f"{sign}{v} {s['stat']}"

def E(a, b):
    edges.append(["node_" + a, "node_" + b])

# ---------------------------------------------------------------- centre
RING = {90: "s", 150: "sg", 210: "g", 270: "gz", 330: "z", 30: "sz"}
add("pole", "notable", 0, 0, S(life_pct=6, will_pct=6, sanity_loss_pct=-6, str_flat=5, dex_flat=5, int_flat=5),
    "The Pole That Moved", "The Pole That Moved",
    "The star every sailor steered by has slipped a finger's width. +6% Life, +6% Will, 6% reduced Sanity loss, +5 to all Attributes.")
ring_stats = {"s": S(life_flat=8), "g": S(life_flat=8), "z": S(life_flat=8),
              "sg": S(will_flat=8), "gz": S(will_flat=8), "sz": S(sanity_loss_pct=-3)}
angles = [90, 150, 210, 270, 330, 30]
for a in angles:
    add(f"ring_{RING[a]}", "minor", 110, a, ring_stats[RING[a]], "The Pole That Moved")
for i, a in enumerate(angles):
    E(f"ring_{RING[a]}", f"ring_{RING[angles[(i + 1) % 6]]}")
for a in (150, 270, 30):
    E("pole", f"ring_{RING[a]}")

# ---------------------------------------------------------------- classes
CLASSES = {
 "s": dict(cid="occult_scholar", B=90, start_name="The Scholar's Lectern", start_cluster="The Lectern",
   start_desc="Occult Scholar begins here. A reading-lamp in the dark of the chart.",
   core=S(int_flat=10),
   l_cluster="The Lantern", l=[S(will_flat=12), S(sanity_loss_pct=-5)],
   l3=("Lamp Against the Dark", S(will_regen_pct=20, sanity_loss_pct=-8, light_radius_pct=15),
       "The wick is trimmed, the glass is clean, and the shadows keep their distance. +20% Will regeneration, 8% reduced Sanity loss, +15% light radius."),
   m_cluster="The Marginal Hand", m=[S(spell_damage_pct=8), S(cast_speed_pct=4)],
   m3=("Annotated in a Dead Hand", S(spell_damage_pct=16, marginalia_max_stacks=1),
       "Someone has been writing in your books. The handwriting is yours, from a later date. +16% Spell damage, +1 maximum Marginalia."),
   o_cluster="The Unbound Library",
   o=[S(int_flat=10), S(eldritch_damage_pct=10)],
   o3=("Forbidden Folio", S(eldritch_damage_pct=18, dread_chance_pct=10, int_flat=5),
       "Catalogued under no subject. +18% Eldritch damage, +10% chance to inflict Dread, +5 Intellect."),
   o4a=S(crit_chance_pct=12), o4b=S(spell_damage_pct=8), o5=S(will_pct=8),
   o6=("Geometry of the Garret", S(cast_speed_pct=8, crit_chance_pct=20, crit_multi_pct=15),
       "The corner of the attic room meets at an angle the plaster should not allow. +8% Cast speed, +20% Critical chance, +15% Critical multiplier."),
   o7=S(eldritch_damage_pct=10),
   ks=("Unbound Mind", "keystone_unbound_mind",
       S(keystone_unbound_mind=1, damage_pct=25, marginalia_max_stacks=1, sanity_restore_cap=50),
       "KEYSTONE. You have read the last page. +25% Damage. +1 maximum Marginalia. DRAWBACK: Sanity cannot be restored above 50 by any source (havens, tonics, passives); a Breakdown resets you to 15 Sanity instead of the normal value."),
   f_cluster="The Wainscot", f=[S(minion_damage_pct=10), S(minion_life_pct=12)],
   f3=("The Thing in the Wainscot", S(minion_damage_pct=20, minion_attack_speed_pct=10, minion_life_pct=10),
       "It scratches all night. It answers when you call it by the name you found. +20% Minion damage, +10% Minion attack speed, +10% Minion life."),
   c_cluster="The Unread Page", c=[S(curse_effect_pct=6), S(curse_duration_pct=15)],
   c3=("Words Better Left Unread", S(curse_effect_pct=15, aoe_pct=10),
       "Spoken once, they cannot be unheard by anyone in earshot. +15% Curse effect, +10% Area of effect."),
 ),
 "g": dict(cid="gunfighter", B=210, start_name="The Gunfighter's Badge", start_cluster="The Badge",
   start_desc="Gunfighter begins here. A tarnished shield of tin, or a soldier's tag, catching starlight.",
   core=S(dex_flat=10),
   l_cluster="The Trench", l=[S(life_flat=12), S(evasion_pct=10)],
   l3=("Over the Top", S(life_pct=8, evasion_pct=15, movement_speed_pct=4),
       "You went over once at the Argonne. Nothing in Marrow Harbor is worse. Yet. +8% Life, +15% Evasion, +4% Movement speed."),
   m_cluster="The Inscribed Round", m=[S(eldritch_damage_pct=8), S(projectile_damage_pct=8)],
   m3=("Scripture in the Casing", S(inscribed_rounds_flat=1, eldritch_damage_pct=12),
       "A verse scratched into brass with a nail, one letter per round. +1 Inscribed Round per cylinder, +12% Eldritch damage."),
   o_cluster="The Long Night Road",
   o=[S(dex_flat=10), S(projectile_damage_pct=10)],
   o3=("Dead-Eye", S(crit_chance_pct=20, projectile_damage_pct=12),
       "You only miss on purpose. +20% Critical chance, +12% Projectile damage."),
   o4a=S(attack_speed_pct=5), o4b=S(reload_speed_pct=10), o5=S(crit_multi_pct=10),
   o6=("Six for the Devil", S(chamber_count_flat=1, attack_speed_pct=6, crit_multi_pct=15),
       "There is always one more round than you counted. +1 Chamber on firearms, +6% Attack speed, +15% Critical multiplier."),
   o7=S(projectile_damage_pct=10),
   ks=("Dead Man's Hand", "keystone_dead_mans_hand",
       S(keystone_dead_mans_hand=1, crit_multi_pct=75, reload_speed_pct=-20),
       "KEYSTONE. Aces and eights. Your Critical chance is 0 for every shot EXCEPT the last round fired from each cylinder or magazine, which always critically strikes and has +75% Critical multiplier. DRAWBACK: 20% reduced Reload speed; non-firearm hits can never critically strike."),
   f_cluster="The Snare", f=[S(trap_damage_pct=10), S(trap_throw_speed_pct=8)],
   f3=("Bear-Trap Patience", S(trap_damage_pct=20, aoe_pct=10, trap_cooldown_recovery_pct=10),
       "Set it, step back, light a cigarette. +20% Trap damage, +10% Area of effect, +10% Trap cooldown recovery."),
   c_cluster="The Getaway Car", c=[S(movement_speed_pct=3), S(dodge_cooldown_pct=-8)],
   c3=("Running Boards and Rain", S(movement_speed_pct=6, dodge_cooldown_pct=-12, reload_on_dodge_flat=1),
       "Model T, engine running, headlamps off. +6% Movement speed, 12% faster Dodge recovery, Dodge roll loads +1 additional round."),
 ),
 "z": dict(cid="zealot", B=330, start_name="The Zealot's Anvil", start_cluster="The Anvil",
   start_desc="Zealot begins here. An anvil, or an altar; from far enough away they look the same.",
   core=S(str_flat=10),
   l_cluster="The Penitent", l=[S(sanity_loss_pct=-5), S(fervour_gain_pct=10)],
   l3=("Mortification", S(fervour_sanity_absorb_pct=25, sanity_loss_pct=-8, life_flat=15),
       "Pain is a door you can hold shut. +25% Sanity absorbed per point of Fervour, 8% reduced Sanity loss, +15 Life."),
   m_cluster="The Ring", m=[S(melee_damage_pct=8), S(attack_speed_pct=4)],
   m3=("The Eighth Round", S(attack_speed_pct=8, melee_damage_pct=12, stagger_pct=15),
       "By the eighth round the other fellow is tired. You are never tired. +8% Attack speed, +12% Melee damage, +15% Stagger dealt."),
   o_cluster="The Anchor",
   o=[S(str_flat=10), S(armour_pct=12)],
   o3=("Dockside Shoulders", S(life_pct=10, armour_pct=20),
       "Twelve years hauling cod and ice. +10% Life, +20% Armour."),
   o4a=S(life_flat=15), o4b=S(block_chance_pct=3), o5=S(life_regen_flat=2),
   o6=("Weighed Down With Chain", S(armour_pct=25, stagger_resist_pct=20, life_pct=6),
       "The chain was meant to keep you on the bottom. You walked back up wearing it. +25% Armour, +20% Stagger resistance, +6% Life."),
   o7=S(physical_damage_pct=10),
   ks=("The Unbending Vow", "keystone_unbending_vow",
       S(keystone_unbending_vow=1, armour_pct=30, life_pct=12),
       "KEYSTONE. You do not run from what comes out of the water. +30% Armour, +12% Life. Your Dodge roll is replaced by BRACE: for 1.0 s you take 50% less damage, cannot be staggered or knocked back, and restore 10 Fervour per hit taken; same cooldown as Dodge. DRAWBACK: you can never Dodge roll (no i-frames, no repositioning)."),
   f_cluster="The Reliquary", f=[S(fire_damage_pct=10), S(fire_res=10)],
   f3=("Bone of a Saint, Unconfirmed", S(fire_damage_pct=15, burn_chance_pct=10, eldritch_res=8),
       "The diocese never verified it. It burns warm in your pocket anyway. +15% Fire damage, +10% chance to Burn, +8% Eldritch resistance."),
   c_cluster="The Bell Rope", c=[S(stun_duration_pct=10), S(aoe_pct=6)],
   c3=("Ring the Bell Backwards", S(aoe_pct=12, stun_duration_pct=15, stagger_pct=15),
       "Rung backwards, a church bell calls things to stop. +12% Area of effect, +15% Stun duration, +15% Stagger dealt."),
 ),
}

for k, c in CLASSES.items():
    B = c["B"]
    add(f"{k}_start", "start", 260, B, [], c["start_cluster"], c["start_name"], c["start_desc"], class_start=c["cid"])
    add(f"{k}_core", "minor", 175, B, c["core"], c["start_cluster"])
    E(f"{k}_start", f"{k}_core"); E(f"{k}_core", f"ring_{k}")
    # left (+) and right (-) branches
    for side, sgn in (("l", 1), ("m", -1)):
        prev = f"{k}_start"
        for i, (r, off) in enumerate(((330, 9), (390, 18))):
            nid = add(f"{k}_{side}{i+1}", "minor", r, B + sgn * off, c[side][i], c[f"{side}_cluster"])
            E(prev, f"{k}_{side}{i+1}"); prev = f"{k}_{side}{i+1}"
        nm, st, ds = c[f"{side}3"]
        add(f"{k}_{side}3", "notable", 440, B + sgn * 27, st, c[f"{side}_cluster"], nm, ds)
        E(prev, f"{k}_{side}3")
    # outward spine
    oc = c["o_cluster"]
    add(f"{k}_o1", "minor", 340, B, c["o"][0], oc); E(f"{k}_start", f"{k}_o1")
    add(f"{k}_o2", "minor", 410, B, c["o"][1], oc); E(f"{k}_o1", f"{k}_o2")
    nm, st, ds = c["o3"]; add(f"{k}_o3", "notable", 480, B, st, oc, nm, ds); E(f"{k}_o2", f"{k}_o3")
    add(f"{k}_o4a", "minor", 555, B + 6, c["o4a"], oc)
    add(f"{k}_o4b", "minor", 555, B - 6, c["o4b"], oc)
    add(f"{k}_o5", "minor", 625, B, c["o5"], oc)
    for x in ("o4a", "o4b"):
        E(f"{k}_o3", f"{k}_{x}"); E(f"{k}_{x}", f"{k}_o5")
    nm, st, ds = c["o6"]; add(f"{k}_o6", "notable", 695, B, st, oc, nm, ds); E(f"{k}_o5", f"{k}_o6")
    add(f"{k}_o7", "minor", 765, B, c["o7"], oc); E(f"{k}_o6", f"{k}_o7")
    nm, _, st, ds = c["ks"]; add(f"{k}_ks", "keystone", 850, B, st, oc, nm, ds); E(f"{k}_o7", f"{k}_ks")
    # side clusters off o3
    for side, sgn in (("f", 1), ("c", -1)):
        prev = f"{k}_o3"
        for i, (r, off) in enumerate(((510, 15), (570, 20))):
            add(f"{k}_{side}{i+1}", "minor", r, B + sgn * off, c[side][i], c[f"{side}_cluster"])
            E(prev, f"{k}_{side}{i+1}"); prev = f"{k}_{side}{i+1}"
        nm, st, ds = c[f"{side}3"]
        add(f"{k}_{side}3", "notable", 630, B + sgn * 23, st, c[f"{side}_cluster"], nm, ds)
        E(prev, f"{k}_{side}3")

# ---------------------------------------------------------------- hybrid (shared) regions
# a = class at H-60 (enters via its l3), b = class at H+60 (enters via its m3)
HYB = {
 "sg": dict(H=150, A="s", Bc="g", cluster="The Witch-House",
   inner=S(int_flat=5, dex_flat=5), ea=S(cast_speed_pct=4), eb=S(attack_speed_pct=4),
   a2=S(crit_chance_pct=10), b2=S(crit_chance_pct=10),
   hub=("Angles That Are Not Right", S(crit_chance_pct=20, damage_pct=10, sanity_loss_pct=5),
        "Count the corners of the room again. +20% Critical chance, +10% Damage, but 5% increased Sanity loss."),
   sa1=S(lightning_damage_pct=10),
   sa=("Static Between Stations", S(lightning_damage_pct=18, shock_chance_pct=10),
       "Turn the wireless dial between the stations and someone is whispering numbers. +18% Lightning damage, +10% chance to Shock."),
   sb1=S(cold_damage_pct=10),
   sb=("Frost on the Inside of the Glass", S(cold_damage_pct=18, chill_effect_pct=15),
       "The window rimes over from the room side. +18% Cold damage, +15% Chill effect."),
   h1=S(movement_speed_pct=3),
   h2=("The Landlady Never Saw Him Leave", S(dodge_cooldown_pct=-10, movement_speed_pct=5, evasion_pct=15),
       "The door was bolted from the inside. 10% faster Dodge recovery, +5% Movement speed, +15% Evasion."),
   ks=("Wrong Angles", S(keystone_wrong_angles=1, dodge_cooldown_pct=-30),
       "KEYSTONE. You have learned to step through the corner. Your Dodge roll becomes a BLINK: instant 6 m teleport toward the cursor, passes through enemies and gaps up to 1 m, 0.25 s of i-frames on arrival; 30% faster Dodge recovery. DRAWBACK: every blink costs 3 Sanity; blinking while Mad (sanity 1-24) spawns one hallucinated phantom at your departure point."),
 ),
 "gz": dict(H=270, A="g", Bc="z", cluster="The Speakeasy",
   inner=S(dex_flat=5, str_flat=5), ea=S(attack_damage_pct=8), eb=S(life_flat=12),
   a2=S(physical_damage_pct=10), b2=S(armour_pct=10),
   hub=("Last Call at the Blind Tiger", S(attack_speed_pct=8, life_on_kill_flat=5, physical_damage_pct=12),
        "The band plays faster when the raid whistle blows. +8% Attack speed, +5 Life on kill, +12% Physical damage."),
   sa1=S(bleed_chance_pct=8),
   sa=("Razor in the Hatband", S(bleed_chance_pct=15, bleed_damage_pct=20),
       "A gentleman never shows it until it's already over. +15% chance to Bleed, +20% Bleed damage."),
   sb1=S(tonic_charges_pct=10),
   sb=("Bathtub Gin", S(tonic_effect_pct=20, tonic_charges_pct=15, sanity_restore_pct=10),
       "Strictly medicinal. +20% Tonic effect, +15% Tonic charges gained, +10% Sanity restored."),
   h1=S(life_pct=4),
   h2=("Raid at Midnight", S(movement_speed_pct=4, attack_speed_pct=6, stagger_pct=10),
       "Out the back, over the wall, into the fog. +4% Movement speed, +6% Attack speed, +10% Stagger dealt."),
   ks=("Dry Law", S(keystone_dry_law=1, life_regen_pct=1.5, life_on_kill_pct=4),
       "KEYSTONE. You took the pledge, and meant it. Regenerate 1.5% of maximum Life per second; recover 4% of maximum Life on kill. DRAWBACK: you cannot use Tonics of any kind (life or sanity)."),
 ),
 "sz": dict(H=30, A="z", Bc="s", cluster="The Drowned Choir",
   inner=S(str_flat=5, int_flat=5), ea=S(eldritch_damage_pct=8), eb=S(eldritch_damage_pct=8),
   a2=S(dread_chance_pct=6), b2=S(sanity_loss_pct=-4),
   hub=("Hymnal Swollen With Seawater", S(eldritch_damage_pct=18, dread_effect_pct=15, eldritch_res=10),
        "The pages are stuck together, but the choir sings from it anyway. +18% Eldritch damage, +15% Dread effect, +10% Eldritch resistance."),
   sa1=S(eldritch_res=8),
   sa=("The Bell Under the Water", S(eldritch_res=15, sanity_loss_pct=-10, life_pct=5),
       "On still nights it rings from beneath the harbour. Learn its rhythm and it cannot startle you. +15% Eldritch resistance, 10% reduced Sanity loss, +5% Life."),
   sb1=S(will_regen_pct=10),
   sb=("Antiphon", S(will_regen_pct=20, will_pct=10, curse_effect_pct=8),
       "You sing a line; something below sings the reply. +20% Will regeneration, +10% Will, +8% Curse effect."),
   h1=S(eldritch_damage_pct=10),
   h2=("What the Tide Returns", S(sanity_restore_pct=15, life_on_kill_flat=4, eldritch_damage_pct=10),
       "The sea gives back what it takes, mostly. +15% Sanity restored, +4 Life on kill, +10% Eldritch damage."),
   ks=("Hymn from Below", S(keystone_hymn_from_below=1, phys_to_eldritch_pct=40, dread_chance_pct=25, eldritch_damage_taken_pct=20),
       "KEYSTONE. You know the words now. 40% of Physical damage you deal is converted to Eldritch; +25% chance to inflict Dread with Eldritch hits; Dread you inflict also slows enemy attack speed by 10%. DRAWBACK: you take 20% increased Eldritch damage (which also drains more Sanity)."),
 ),
}

for k, h in HYB.items():
    H, cl = h["H"], h["cluster"]
    add(f"{k}_inner", "minor", 330, H, h["inner"], cl)
    add(f"{k}_ea", "minor", 500, H - 22, h["ea"], cl)
    add(f"{k}_eb", "minor", 500, H + 22, h["eb"], cl)
    add(f"{k}_a2", "minor", 575, H - 11, h["a2"], cl)
    add(f"{k}_b2", "minor", 575, H + 11, h["b2"], cl)
    nm, st, ds = h["hub"]; add(f"{k}_hub", "notable", 630, H, st, cl, nm, ds)
    add(f"{k}_sa1", "minor", 655, H - 22, h["sa1"], cl)
    nm, st, ds = h["sa"]; add(f"{k}_sa", "notable", 735, H - 28, st, cl, nm, ds)
    add(f"{k}_sb1", "minor", 655, H + 22, h["sb1"], cl)
    nm, st, ds = h["sb"]; add(f"{k}_sb", "notable", 735, H + 28, st, cl, nm, ds)
    add(f"{k}_h1", "minor", 700, H, h["h1"], cl)
    nm, st, ds = h["h2"]; add(f"{k}_h2", "notable", 770, H, st, cl, nm, ds)
    nm, st, ds = h["ks"]; add(f"{k}_ks", "keystone", 860, H, st, cl, nm, ds)
    for a, b in [(f"ring_{k}", f"{k}_inner"), (f"{k}_inner", f"{k}_ea"), (f"{k}_inner", f"{k}_eb"),
                 (f"{h['A']}_l3", f"{k}_ea"), (f"{h['Bc']}_m3", f"{k}_eb"),
                 (f"{k}_ea", f"{k}_a2"), (f"{k}_eb", f"{k}_b2"), (f"{k}_a2", f"{k}_hub"), (f"{k}_b2", f"{k}_hub"),
                 (f"{k}_a2", f"{k}_sa1"), (f"{k}_sa1", f"{k}_sa"), (f"{k}_b2", f"{k}_sb1"), (f"{k}_sb1", f"{k}_sb"),
                 (f"{k}_hub", f"{k}_h1"), (f"{k}_h1", f"{k}_h2"), (f"{k}_h2", f"{k}_ks")]:
        E(a, b)

# ---------------------------------------------------------------- rim arcs (shared outer regions)
RIM = [
 # (class, hybrid, direction sign, cluster, r1, notable, r3)
 ("s", "sg", +1, "The Comet's Tail", S(int_flat=8),
  ("Ill Omen over Essex", S(crit_chance_pct=15, spell_damage_pct=10), "The almanac did not predict it. The almanac's author has since stopped sleeping. +15% Critical chance, +10% Spell damage."), S(dex_flat=8)),
 ("s", "sz", -1, "The Ebbing Arc", S(int_flat=8),
  ("Low Tide at the Wrong Hour", S(eldritch_damage_pct=12, will_pct=8), "The harbour drained at noon and showed what lies on the bottom. +12% Eldritch damage, +8% Will."), S(str_flat=8)),
 ("g", "sg", -1, "Orion Misplaced", S(dex_flat=8),
  ("The Hunter Has Moved", S(projectile_damage_pct=12, crit_multi_pct=12), "His belt is where it always was. His bow arm is pointing at you. +12% Projectile damage, +12% Critical multiplier."), S(int_flat=8)),
 ("g", "gz", +1, "The Hangman's Belt", S(dex_flat=8),
  ("Three Knots", S(attack_speed_pct=6, life_flat=15), "One for the thief, one for the liar, one kept spare. +6% Attack speed, +15 Life."), S(str_flat=8)),
 ("z", "gz", -1, "The Broken Plough", S(str_flat=8),
  ("Furrow of Iron", S(armour_pct=15, melee_damage_pct=10), "The ploughshare struck something under Thessaly's field and rang like a bell. +15% Armour, +10% Melee damage."), S(dex_flat=8)),
 ("z", "sz", +1, "The Fisher's Net", S(str_flat=8),
  ("Hauled Up Wrong", S(life_pct=6, eldritch_res=10), "The net came up full and none of it had eyes where eyes go. +6% Life, +10% Eldritch resistance."), S(int_flat=8)),
]
for c, hk, sgn, cl, r1, nt, r3 in RIM:
    B = CLASSES[c]["B"]
    base = f"rim_{c}_{hk}"
    add(f"{base}_1", "minor", 890, B + sgn * 15, r1, cl)
    add(f"{base}_2", "notable", 905, B + sgn * 30, nt[1], cl, nt[0], nt[2])
    add(f"{base}_3", "minor", 890, B + sgn * 45, r3, cl)
    E(f"{c}_o7", f"{base}_1"); E(f"{base}_1", f"{base}_2"); E(f"{base}_2", f"{base}_3"); E(f"{base}_3", f"{hk}_h2")

# ---------------------------------------------------------------- validation
ids = [n["id"] for n in nodes]
assert len(ids) == len(set(ids)), "duplicate ids"
adj = {i: set() for i in ids}
seen_e = set()
for a, b in edges:
    assert a in adj and b in adj, ("dangling", a, b)
    assert a != b
    key = frozenset((a, b)); assert key not in seen_e, ("dup edge", a, b); seen_e.add(key)
    adj[a].add(b); adj[b].add(a)

def bfs(src):
    d = {src: 0}; q = deque([src])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in d:
                d[v] = d[u] + 1; q.append(v)
    return d

d0 = bfs(ids[0]); assert len(d0) == len(ids), "graph not connected"
# min spacing
mind = min((math.dist((a["x"], a["y"]), (b["x"], b["y"])), a["id"], b["id"])
           for i, a in enumerate(nodes) for b in nodes[i + 1:])
counts = {}
for n in nodes: counts[n["type"]] = counts.get(n["type"], 0) + 1
print("nodes", len(nodes), counts, "edges", len(edges))
print("min spacing", mind)
keys = [n["id"] for n in nodes if n["type"] == "keystone"]
report = []
for k, c in CLASSES.items():
    d = bfs(f"node_{k}_start")
    within16 = sum(1 for v in d.values() if 1 <= v <= 16)
    within8 = sum(1 for v in d.values() if 1 <= v <= 8)
    kd = {kk: d[kk] for kk in keys}
    line = f"{c['cid']}: nodes within 8 pts={within8}, within 16 pts={within16}; keystone costs (points)=" + \
           ", ".join(f"{idx[kk]['name']}={v}" for kk, v in sorted(kd.items(), key=lambda t: t[1]))
    print(line); report.append(line)
stat_ids = sorted({s["stat"] for n in nodes for s in n["stats"]})
print("stat ids", len(stat_ids), stat_ids)

out = {"version": 1, "coordinate_system": "tree units, x right, y up (flip y for screen space); origin = The Pole That Moved",
       "points_available_in_slice": 16, "nodes": nodes, "edges": edges}
with open(OUT_JSON, "w") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)

# markdown fragment
md = ["| Cluster | Node id | Name | Type | Stats |", "|---|---|---|---|---|"]
for n in nodes:
    if n["type"] in ("notable", "keystone", "start"):
        md.append(f"| {n['cluster']} | `{n['id']}` | {n['name']} | {n['type']} | " +
                  (", ".join(f"`{s['stat']}` {s['kind']} {s['value']}" for s in n["stats"]) or "—") + " |")
with open(OUT_MD, "w") as f:
    f.write("\n".join(md) + "\n\n### Reachability (validated)\n\n" + "\n".join("- " + r for r in report) +
            f"\n\nTotals: {len(nodes)} nodes ({', '.join(f'{v} {k}' for k, v in counts.items())}), {len(edges)} edges.\n\n" +
            "### Stat ids used in constellation.json\n\n" + ", ".join(f"`{s}`" for s in stat_ids) + "\n")
