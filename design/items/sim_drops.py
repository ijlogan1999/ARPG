#!/usr/bin/env python3
"""Drop / item-generation simulator for Project Drowned Star (Items & Loot design).

Reads design/data_drafts/items.json and:
  1. generates 1000 items each at ilvl 1, 8 and 15 from normal monsters (no rarity bonus)
     and prints the rarity distribution, affix stats and sample items;
  2. simulates a full Act I run (assumed kill counts per zone) many times and prints the
     expected loot haul: items by rarity, uniques, reagents, dollars and vendor value.

Usage:  python3 sim_drops.py [--seed N] [--runs N] [--class gunfighter|occult_scholar|zealot]
The item-generation rules here are the reference implementation for the Items Programmer.
"""
import argparse
import json
import os
import random
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data_drafts", "items.json"))

CLASS_PRIMARY = {"gunfighter": "dex", "occult_scholar": "int", "zealot": "str"}
RARITY_ORDER = ["common", "magic", "rare", "unique"]


def wchoice(rng, items, weights):
    total = sum(weights)
    if total <= 0:
        return None
    r = rng.uniform(0, total)
    acc = 0.0
    for it, w in zip(items, weights):
        acc += w
        if r <= acc:
            return it
    return items[-1]


class Loot:
    def __init__(self, data, rng, player_class="gunfighter"):
        self.d = data
        self.rng = rng
        self.primary = CLASS_PRIMARY[player_class]
        self.bases = data["bases"]
        self.base_by_id = {b["id"]: b for b in self.bases}
        self.affixes = data["affixes"]
        self.rules = data["drop_rules"]
        self.uniques = data["uniques"]

    # ---------------------------------------------------------------- base & rarity
    def pick_base(self, ilvl):
        cats = self.rules["category_weights"]
        while True:
            cat = wchoice(self.rng, list(cats), list(cats.values()))
            pool = [b for b in self.bases if b["category"] == cat and b["drop_level"] <= ilvl]
            if pool:
                break
        mult = self.rules["smart_loot"]["primary_attribute_weight_mult"]
        weights = [b["drop_weight"] * (mult if self.primary in b.get("attr_req", {}) else 1) for b in pool]
        return wchoice(self.rng, pool, weights)

    def roll_rarity(self, ilvl, rarity_pct=0, min_rarity="common"):
        w = dict(self.rules["rarity_weights"])
        f = 1 + rarity_pct / 100
        curve = min(1.0, 0.4 + 0.06 * ilvl)
        w["magic"] *= f
        w["rare"] *= f * curve
        w["unique"] *= f * curve
        floor = RARITY_ORDER.index(min_rarity)
        names = [r for r in RARITY_ORDER if RARITY_ORDER.index(r) >= floor]
        return wchoice(self.rng, names, [w[r] for r in names])

    # ---------------------------------------------------------------- affixes
    def eligible_affixes(self, base, ilvl, kind, used_groups):
        out = []
        tags = set(base["tags"])
        for a in self.affixes:
            if a["type"] != kind or a["group"] in used_groups:
                continue
            if not tags.intersection(a["allowed_tags"]):
                continue
            tiers = [t for t in a["tiers"] if t["ilvl"] <= ilvl]
            if tiers:
                out.append((a, tiers))
        return out

    def roll_affix(self, base, ilvl, kind, used_groups):
        pool = self.eligible_affixes(base, ilvl, kind, used_groups)
        if not pool:
            return None
        a, tiers = wchoice(self.rng, pool, [p[0]["weight"] for p in pool])
        tw = self.rules["tier_weights"]
        t = wchoice(self.rng, tiers, [tw[str(x["tier"])] for x in tiers])
        vals = []
        mult = 1.0
        if base.get("hands") == 2 and "two_hand_multiplier" in a:
            mult *= a["two_hand_multiplier"]
        if "class_multiplier" in a:
            mult *= a["class_multiplier"].get(base["item_class"], 1)
        for slot in base["equip_slots"]:
            if "slot_multiplier" in a:
                mult *= a["slot_multiplier"].get(slot, 1)
        for tag in base["tags"]:
            if "slot_multiplier" in a and tag == "shield":
                mult *= a["slot_multiplier"].get("shield", 1)
        for st in t["stats"]:
            lo, hi = st["min"] * mult, st["max"] * mult
            v = self.rng.uniform(lo, hi)
            v = round(v, 1) if isinstance(st["min"], float) else int(round(v))
            vals.append(v)
        used_groups.add(a["group"])
        return {"id": a["id"], "name": a["name"], "type": kind, "tier": t["tier"], "values": vals, "text": a["text"]}

    def roll_affixes(self, base, ilvl, rarity):
        lim = self.rules["affix_limits"][rarity]
        if rarity == "magic":
            cw = self.rules["magic_affix_count_weights"]
        else:
            cw = self.rules["rare_affix_count_weights"]
        n = int(wchoice(self.rng, list(cw), list(cw.values())))
        out, used = [], set()
        counts = {"prefix": 0, "suffix": 0}
        for _ in range(n):
            kinds = [k for k in ("prefix", "suffix") if counts[k] < lim[k]]
            self.rng.shuffle(kinds)
            got = None
            for k in kinds:
                got = self.roll_affix(base, ilvl, k, used)
                if got:
                    counts[k] += 1
                    out.append(got)
                    break
            if not got:
                break
        return out

    # ---------------------------------------------------------------- items
    def rare_name(self, base):
        rn = self.d["rare_names"]
        if "firearm" in base["tags"]:
            key = "firearm"
        elif base["item_class"] == "tome":
            key = "tome"
        elif base["category"] == "weapon":
            key = "weapon"
        elif base["category"] == "armour":
            key = "armour"
        elif base["category"] == "off_hand":
            key = "off_hand"
        elif base["item_class"] == "charm":
            key = "charm"
        else:
            key = "jewellery"
        return f'{self.rng.choice(rn["first"])} {self.rng.choice(rn["second"][key])}'

    def roll_implicits(self, imps):
        return [{"stat": i["stat"], "value": self.rng.randint(i["min"], i["max"]) if isinstance(i["min"], int) else i["min"], "text": i["text"]} for i in imps]

    def make_item(self, ilvl, rarity_pct=0, min_rarity="common", unique_mult=1.0):
        rarity = self.roll_rarity(ilvl, rarity_pct * 1.0, min_rarity)
        if rarity == "unique":
            pool = [u for u in self.uniques if u["world_drop"] and u["drop_level"] <= ilvl and u["weight"] > 0]
            if pool:
                u = wchoice(self.rng, pool, [x["weight"] for x in pool])
                return self.make_unique(u, ilvl)
            rarity = "rare"
        base = self.pick_base(ilvl)
        item = {"ilvl": ilvl, "rarity": rarity, "base": base, "implicits": self.roll_implicits(base["implicits"]), "affixes": []}
        if rarity in ("magic", "rare"):
            item["affixes"] = self.roll_affixes(base, ilvl, rarity)
        if rarity == "magic":
            p = next((a["name"] for a in item["affixes"] if a["type"] == "prefix"), "")
            s = next((a["name"] for a in item["affixes"] if a["type"] == "suffix"), "")
            item["name"] = " ".join(x for x in (p, base["name"], s) if x)
        elif rarity == "rare":
            item["name"] = self.rare_name(base)
        else:
            item["name"] = base["name"]
        item["identified"] = rarity in ("common", "magic")
        return item

    def make_unique(self, u, ilvl):
        base = self.base_by_id[u["base"]]
        mods = []
        for mm in u["mods"]:
            v = self.rng.randint(mm["min"], mm["max"]) if isinstance(mm["min"], int) else mm["min"]
            mods.append({"stat": mm["stat"], "value": v, "text": mm["text"]})
        return {"ilvl": ilvl, "rarity": "unique", "base": base, "unique_id": u["id"], "name": u["name_placeholder"],
                "implicits": self.roll_implicits(base["implicits"]), "unique_mods": mods, "effects": u["effects"], "affixes": [], "identified": False}

    def value(self, item):
        v = self.d["vendor"]
        n = len(item["affixes"]) if item["rarity"] != "unique" else 4
        val = item["base"]["vendor_base_value"] * v["rarity_mult"][item["rarity"]] * (1 + 0.05 * item["ilvl"]) * (1 + 0.08 * n)
        return val

    def sell_price(self, item):
        return max(1, int(self.value(item) * 0.5))

    def buy_price(self, item):
        import math
        return math.ceil(self.value(item) * 4)

    # ---------------------------------------------------------------- monsters & chests
    def gold(self, ilvl, mult):
        return max(1, round((1 + 0.8 * ilvl) * mult * self.rng.uniform(0.6, 1.4)))

    def reagent(self, ilvl, unseen=False):
        pool = [r for r in self.d["reagents"] if r["min_ilvl"] <= ilvl]
        w = [r["drop_weight"] * (r.get("unseen_weight_mult", 1) if unseen else 1) for r in pool]
        return wchoice(self.rng, pool, w)["id"]

    def roll_table(self, t, ilvl, unseen=False, player_rarity=0):
        """t: a monster-rarity or chest entry from the JSON. Returns (items, reagents, dollars, tonics)."""
        ub = self.rules["unseen_bonus"] if unseen else {}
        rarity_pct = t.get("rarity_bonus_pct", 0) + ub.get("rarity_bonus_pct", 0) + player_rarity
        qty = 1 + (t.get("quantity_bonus_pct", 0) + ub.get("quantity_bonus_pct", 0)) / 100
        min_r = ub.get("min_drop_rarity", "common")
        items = []
        for g in t.get("guaranteed", []):
            for _ in range(g["count"]):
                floor = max(RARITY_ORDER.index(g["min_rarity"]), RARITY_ORDER.index(min_r))
                items.append(self.make_item(ilvl, rarity_pct, RARITY_ORDER[floor]))
        for _ in range(t["item_pulls"]):
            if self.rng.random() * 100 < t["item_chance_pct"] * qty:
                items.append(self.make_item(ilvl, rarity_pct, min_r))
        reagents = []
        rc = t.get("reagent_chance_pct", 0) * (ub.get("reagent_chance_mult", 1))
        for _ in range(t.get("reagent_guaranteed", 0)):
            reagents.append(self.reagent(ilvl, unseen))
        for _ in range(t.get("reagent_pulls", 1)):
            if self.rng.random() * 100 < rc:
                reagents.append(self.reagent(ilvl, unseen))
        dollars = self.gold(ilvl, t["gold_mult"]) if self.rng.random() * 100 < t["gold_chance_pct"] else 0
        tonics = 1 if self.rng.random() * 100 < t.get("tonic_chance_pct", 0) else 0
        return items, reagents, dollars, tonics

    def boss_unique(self, pool_id, first_kill=True):
        bp = self.d["boss_pools"][pool_id]
        chance = 100 if (bp.get("guaranteed_first_kill") and first_kill) else bp.get("chance_pct", bp.get("repeat_chance_pct", 0))
        if self.rng.random() * 100 < chance:
            u = wchoice(self.rng, bp["pool"], [p["weight"] for p in bp["pool"]])
            uq = next(x for x in self.uniques if x["id"] == u["unique"])
            return uq
        return None


# -------------------------------------------------------------------- formatting
def fmt_text(text, values):
    if "{lo}" in text:
        return text.replace("{lo}", str(values[0])).replace("{hi}", str(values[1]))
    out = text
    for i, v in enumerate(values):
        out = out.replace("{%d}" % i, str(v))
    return out


def fmt_implicits(imps):
    lines, i = [], 0
    while i < len(imps):
        im = imps[i]
        if im["text"] == "" and i + 1 < len(imps):
            lines.append(fmt_text(imps[i + 1]["text"], [im["value"], imps[i + 1]["value"]]))
            i += 2
            continue
        lines.append(fmt_text(im["text"], [im["value"]]))
        i += 1
    return lines


def show(item):
    b = item["base"]
    out = [f'  [{item["rarity"].upper()}] {item["name"]}' + (f'  ({b["name"]})' if item["rarity"] in ("rare", "unique") else "")]
    bs = b["base_stats"]
    stats = []
    if "physical_min" in bs:
        stats.append(f'{bs["physical_min"]}-{bs["physical_max"]} phys, {bs["attacks_per_second"]} aps, {bs["crit_chance_pct"]}% crit')
    for k in ("armour", "evasion", "ward"):
        if k in bs:
            stats.append(f"{k} {bs[k]}")
    out.append(f'    ilvl {item["ilvl"]} | req lvl {b["level_req"]} {b["attr_req"]} | grid {b["grid"]["w"]}x{b["grid"]["h"]}' + (" | " + ", ".join(stats) if stats else ""))
    for line in fmt_implicits(item["implicits"]):
        out.append(f"    (implicit) {line}")
    for a in item["affixes"]:
        out.append(f'    {fmt_text(a["text"], a["values"]).replace(chr(10), " / ")}   [{a["type"][0].upper()} T{a["tier"]}]')
    for line in fmt_implicits(item.get("unique_mods", [])):
        out.append(f"    {line}")
    for e in item.get("effects", []):
        out.append(f'    * {e["text"]}')
    return "\n".join(out)


# -------------------------------------------------------------------- act simulation
# Assumed Act I encounter counts (the Enemies / Level agents own the real numbers).
ACT = [
    # zone, (ilvl lo, hi), normals, magics, rares, unseen_share, crates, footlockers, strongboxes, specials
    ("z01_rail_cut", (1, 2), 60, 6, 1, 0.00, 10, 2, 0, []),
    ("z02_saltworks", (3, 6), 260, 30, 6, 0.02, 20, 4, 1, []),
    ("z02b_lighthouse", (5, 7), 90, 10, 3, 0.03, 8, 2, 1, ["z02b_lighthouse_keeper_event"]),
    ("z03_hollow_fields", (6, 9), 260, 30, 7, 0.05, 20, 4, 1, ["miniboss_z03"]),
    ("z04_st_brine", (9, 12), 240, 28, 7, 0.06, 18, 4, 1, ["elite_z04", "chest_reliquary"]),
    ("z05_cistern", (12, 15), 160, 20, 5, 0.06, 10, 3, 1, ["boss_tide_bishop"]),
]


def simulate_act(loot, runs):
    tot = Counter()
    uniq_seen = Counter()
    reag = Counter()
    rarity_by_zone = defaultdict(Counter)
    for _ in range(runs):
        for zone, (lo, hi), nn, nm, nr, unseen_share, crates, lockers, boxes, specials in ACT:
            def kill(mr, n):
                for _ in range(n):
                    ilvl = loot.rng.randint(lo, hi)
                    unseen = loot.rng.random() < unseen_share
                    items, rg, usd, ton = loot.roll_table(loot.rules["monster_rarity"][mr], ilvl, unseen)
                    yield items, rg, usd, ton
            batches = list(kill("normal", nn)) + list(kill("magic", nm)) + list(kill("rare", nr))
            for ctype, n in (("chest_crate", crates), ("chest_footlocker", lockers), ("chest_strongbox", boxes)):
                for _ in range(n):
                    batches.append(loot.roll_table(loot.d["chests"][ctype], loot.rng.randint(lo, hi)))
            for sp in specials:
                if sp == "chest_reliquary":
                    batches.append(loot.roll_table(loot.d["chests"][sp], hi))
                    continue
                mr = "boss" if sp == "boss_tide_bishop" else "unique"
                if sp == "z02b_lighthouse_keeper_event":
                    mr = "rare"
                batches.append(loot.roll_table(loot.rules["monster_rarity"][mr], min(hi + 1, 15)))
                u = loot.boss_unique(sp, first_kill=True)
                if u:
                    batches.append(([loot.make_unique(u, hi)], [], 0, 0))
            for items, rg, usd, ton in batches:
                for it in items:
                    tot["items"] += 1
                    tot[it["rarity"]] += 1
                    rarity_by_zone[zone][it["rarity"]] += 1
                    tot["vendor_value"] += loot.sell_price(it)
                    tot["buy_" + it["rarity"]] += loot.buy_price(it)
                    if it["rarity"] == "unique":
                        uniq_seen[it["unique_id"]] += 1
                for r in rg:
                    reag[r] += 1
                tot["dollars"] += usd
                tot["tonics"] += ton
    return tot, uniq_seen, reag, rarity_by_zone


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1928)
    ap.add_argument("--runs", type=int, default=200)
    ap.add_argument("--class", dest="cls", default="gunfighter", choices=list(CLASS_PRIMARY))
    ap.add_argument("--samples", type=int, default=2)
    args = ap.parse_args()
    data = json.load(open(DATA))
    rng = random.Random(args.seed)
    loot = Loot(data, rng, args.cls)

    print(f"items.json: {len(data['bases'])} bases, {sum(a['type']=='prefix' for a in data['affixes'])} prefixes, "
          f"{sum(a['type']=='suffix' for a in data['affixes'])} suffixes, {len(data['uniques'])} uniques, {len(data['reagents'])} reagents")
    print(f"seed {args.seed}, player class {args.cls}\n")
    print("=== 1. 1000 items per item level (normal-monster rolls, 0% rarity bonus) ===")
    for ilvl in (1, 8, 15):
        items = [loot.make_item(ilvl) for _ in range(1000)]
        rc = Counter(i["rarity"] for i in items)
        cat = Counter(i["base"]["category"] for i in items)
        mag = [len(i["affixes"]) for i in items if i["rarity"] == "magic"]
        rar = [len(i["affixes"]) for i in items if i["rarity"] == "rare"]
        tiers = Counter(a["tier"] for i in items for a in i["affixes"])
        print(f"\n-- ilvl {ilvl} --")
        print("  rarity:   " + "  ".join(f"{r} {rc[r]/10:.1f}%" for r in RARITY_ORDER))
        print("  category: " + "  ".join(f"{k} {v/10:.1f}%" for k, v in cat.most_common()))
        if mag:
            print(f"  magic avg affixes {sum(mag)/len(mag):.2f}; rare avg affixes {sum(rar)/max(1,len(rar)):.2f}")
        print("  affix tiers rolled: " + "  ".join(f"T{t} {tiers[t]}" for t in sorted(tiers)))
        shown = Counter()
        for it in items:
            if shown[it["rarity"]] < (1 if it["rarity"] in ("common", "magic") else args.samples):
                shown[it["rarity"]] += 1
                print(show(it))

    print("\n=== 2. Full Act I run (assumed encounter counts), mean of %d runs ===" % args.runs)
    tot, uniq, reag, rz = simulate_act(loot, args.runs)
    n = args.runs
    print(f"  items dropped: {tot['items']/n:.1f}  (common {tot['common']/n:.1f}, magic {tot['magic']/n:.1f}, rare {tot['rare']/n:.1f}, unique {tot['unique']/n:.2f})")
    print(f"  dollars picked up: ${tot['dollars']/n:.0f}   vendor would pay for every item: ${tot['vendor_value']/n:.0f}   tonics: {tot['tonics']/n:.1f}")
    print("  vendor BUY price of an average dropped item: " + ", ".join(f"{r} ${tot['buy_'+r]/max(1,tot[r]):.0f}" for r in RARITY_ORDER))
    print("  reagents: " + ", ".join(f"{k} {v/n:.1f}" for k, v in sorted(reag.items(), key=lambda kv: -kv[1])))
    print("  uniques per run by id: " + ", ".join(f"{k} {v/n:.2f}" for k, v in uniq.most_common()))
    print("  rares per zone: " + ", ".join(f"{z} {c['rare']/n:.1f}" for z, c in rz.items()))


if __name__ == "__main__":
    main()
