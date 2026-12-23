"""Fills the stretches of zones.json where nothing happens (see pacing.py). Everything it adds has an id with "_f"; a new run
replaces what the last one added, so it can be run again after a layout changes. Same input, same result.

  python tools/pacing/fill.py
"""
import json, math, random, zlib
from pacing import PACK, ROOT, ROUTES, THING, Zone, gaps, quiet
import os

PATH = os.path.join(ROOT, 'Assets/Data/zones.json')
MAIN, SIDE = 5.6, 8.0          # longest stretch in seconds at walking speed
SPEED = 5.0
PACK_CLEAR, SAFE_CLEAR = 15.0, 18.0
CRATES = {'z01_rail_cut': 10, 'z01b_tide_marsh': 12, 'z02_saltworks': 20, 'z02b_lighthouse': 8, 'z03_hollow_fields': 20, 'z04_st_brine': 18, 'z05_cistern': 10}
CHESTS = {'z02_saltworks': 1, 'z05_cistern': 2}
# Small packs per zone: (template, walks about). Ambushers lie in wait and never walk.
SMALL = {
    'z01_rail_cut': [('pk_few_dockhands', True), ('pk_lone_spitter', False), ('pk_few_dockhands', False)],
    'z01b_tide_marsh': [('pk_few_dockhands', True), ('pk_lone_spitter', False), ('pk_few_dockhands', False)],
    'z02_saltworks': [('pk_few_gutters', True), ('pk_few_dockhands', False), ('pk_gunman_patrol', True), ('pk_lone_crawlers', False)],
    'z02b_lighthouse': [('pk_few_gutters', True), ('pk_few_dockhands', False)],
    'z03_hollow_fields': [('pk_few_husks', True), ('pk_lone_scarecrow', False), ('pk_stray_heifer', True), ('pk_few_husks', False), ('pk_lone_moths', True)],
    'z04_st_brine': [('pk_gunman_patrol', True), ('pk_few_husks', True), ('pk_lone_crawlers', False), ('pk_few_gutters', True)],
    'z05_cistern': [('pk_few_dockhands', False), ('pk_lone_spitter', True), ('pk_lone_crawlers', False), ('pk_gunman_patrol', True)],
}
TEMPLATES = [
    ('pk_few_dockhands', [('enemy_tidebound_dockhand', 2, 2)]), ('pk_lone_spitter', [('enemy_brine_spitter', 1, 1), ('enemy_tidebound_dockhand', 1, 1)]),
    ('pk_few_gutters', [('enemy_gill_gutter', 2, 3)]), ('pk_gunman_patrol', [('enemy_congregation_gunman', 1, 1), ('enemy_hearer', 1, 1)]),
    ('pk_lone_crawlers', [('enemy_lath_crawler', 1, 2)]), ('pk_few_husks', [('enemy_grey_husk', 3, 4)]), ('pk_lone_scarecrow', [('enemy_hue_scarecrow', 1, 1)]),
    ('pk_stray_heifer', [('enemy_blighted_heifer', 1, 1)]), ('pk_lone_moths', [('enemy_hue_moth_swarm', 1, 1)]),
]


class Filler:
    def __init__(self, z):
        self.z, self.zone = z, Zone(z)
        self.rng = random.Random(zlib.crc32(z['id'].encode()))
        self.n, self.turn, self.crates = 0, 0, 0
        self.safe = [(self.zone.ids.index(x['submap']), *x['pos_m']) for k in ('waypoints', 'havens', 'entrances', 'bosses') for x in z[k]]
        self.path = {}

    def level(self, m, p):
        near = [q for q in self.z['fixed_packs'] if '_f' not in q['id'] and self.zone.ids.index(q['submap']) == m]
        return min(near, key=lambda q: math.dist(q['pos_m'], p))['monster_level']

    def cells(self, m, at, reach):
        g = self.zone.maps[m]
        for r in range(len(g)):
            for c in range(len(g[0])):
                p = self.zone.at(m, c, r)
                if self.zone.walk(m, c, r) and math.dist(p, at) <= reach and not quiet(self.z['id'], (m, *p)): yield c, r, p

    def room(self, m, c, r): return all(self.zone.walk(m, c + i, r + j) for i in (-1, 0, 1) for j in (-1, 0, 1))
    def walls(self, m, c, r): return sum(not self.zone.walk(m, c + i, r + j) for i in (-1, 0, 1) for j in (-1, 0, 1))
    def free(self, m, p, d): return all(t[0] != m or math.dist(t[1:3], p) >= d for t in self.zone.things())

    def put(self, m, at, kind, on_path, tight=False):
        """Puts one thing near a place; None when there is no room."""
        if kind == 'pack':
            packs = [t for t in self.zone.things() if t[3] == PACK]
            ok = [(c, r, p) for c, r, p in self.cells(m, at, PACK - 3) if (self.room(m, c, r) or tight and self.walls(m, c, r) <= 4) and self.free(m, p, 4)
                  and all(t[0] != m or math.dist(t[1:3], p) >= (PACK_CLEAR - 4 if tight else PACK_CLEAR) for t in packs) and all(s[0] != m or math.dist(s[1:], p) >= SAFE_CLEAR for s in self.safe)]
            if not ok: return False
            c, r, p = min(ok, key=lambda o: (abs(math.dist(o[2], at) - 5), o[0], o[1]))
            pool = SMALL[self.z['id']]; t, roams = pool[self.turn % len(pool)]; self.turn += 1; self.n += 1
            o = {'id': f"{self.z['id'].split('_')[0]}_f{self.n:02d}", 'template': t, 'monster_level': self.level(m, p), 'magic_chance_pct': self.z['magic_pack_chance_pct'],
                 'rare_chance_pct': 0, 'note': 'Small pack on the way.' + (' Walks about.' if roams else ''), 'small': True}
            if roams: o['roam_m'] = 12
            self.z['fixed_packs'].append({**o, **self.spot(m, c, r, p)})
            return True
        reach = THING - 1.5
        # Not in the way of the walker, against a wall where there is one.
        ok = [(c, r, p) for c, r, p in self.cells(m, at, reach) if self.free(m, p, 5) and all(q[0] != m or math.dist(q[1:], p) >= 2.7 for q in on_path)]
        if not ok: return False
        c, r, p = max(ok, key=lambda o: (min(self.walls(m, o[0], o[1]), 5), -math.dist(o[2], at), o[0]))
        self.thing(kind, m, c, r, p)
        return True

    def thing(self, kind, m, c, r, p):
        self.n += 1
        pre = self.z['id'].split('_')[0]
        if kind == 'chest':
            self.z['chests'].append({'id': f'{pre}_chest_f{self.n:02d}', 'loot_table': 'chest_footlocker', 'desc': 'left on a side way', **self.spot(m, c, r, p)})
            return
        k = self.rng.randint(2, 3); self.crates += k
        self.z['breakables'].append({'id': f'{pre}_f{self.n:02d}_crates', 'count': k, 'loot_table': 'chest_crate', **self.spot(m, c, r, p)})

    def spot(self, m, c, r, p): return {'submap': self.zone.ids[m], 'cell': [c, r], 'pos_m': [p[0], p[1]]}

    def run(self):
        main, sides = ROUTES[self.z['id']]
        all_steps = [p for stops in [main, *sides.values()] for p in self.zone.route(stops)]
        chests, left = CHESTS.get(self.z['id'], 0), []
        for name, stops in [('main', main), *sides.items()]:
            limit, steps, dead = MAIN if name == 'main' else SIDE, self.zone.route(stops), set()
            for turn in range(80):
                found = gaps(self.z['id'], steps, self.zone.things(), SPEED)
                bad = [(g, p) for g, p in found if g > limit and p not in dead]
                if not bad: break
                g, end = max(bad, key=lambda b: b[0])
                i = steps.index(end)
                back = [q for q in steps[max(0, i - int(g * SPEED * 2)):i + 1] if q[0] == end[0]]
                kinds = ['chest'] if name != 'main' and chests > 0 else []
                kinds += ['pack', 'crates'] if turn % 3 != 1 else ['crates', 'pack']
                done = False
                for kind, tight in [(k, False) for k in kinds] + [('pack', True)]:
                    for share in (0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8):
                        q = back[int(len(back) * share)]
                        if self.put(q[0], q[1:], kind, all_steps, tight):
                            done = True; chests -= kind == 'chest'; break
                    if done: break
                if not done: dead.add(end); left.append((name, round(g, 1), end))
        # The rest of the crates go into corners off the way.
        while self.crates < CRATES[self.z['id']]:
            ok = [(m, c, r, p) for m in range(len(self.zone.maps)) for c, r, p in self.cells(m, (0, 0), 1e9)
                  if self.walls(m, c, r) >= 3 and self.free(m, p, 9) and all(q[0] != m or math.dist(q[1:], p) >= 2.7 for q in all_steps)]
            ok = [o for o in ok if any(q[0] == o[0] and math.dist(q[1:], o[3]) < 24 for q in all_steps[::8])]
            if not ok: break
            self.thing('crates', *self.rng.choice(ok))
        return left


def main():
    raw = open(PATH, encoding='utf-8', newline='').read()
    d = json.loads(raw)
    have = {t['id'] for t in d['pack_templates']}
    for i, members in TEMPLATES:
        text = ' + '.join((f'{a}-{b}' if a != b else str(a)) + ' ' + e[6:] for e, a, b in members)
        if i not in have: d['pack_templates'].append({'id': i, 'rare_leader': None, 'members': [{'enemy': e, 'count': [a, b]} for e, a, b in members], 'text': text})
    for z in d['zones']:
        z['fixed_packs'] = [p for p in z['fixed_packs'] if '_f' not in p['id']]
        z['chests'] = [p for p in z['chests'] if '_f' not in p['id']]
        z['breakables'] = []
        if z['id'] not in ROUTES: continue
        f = Filler(z); left = f.run()
        print(z['id'], 'packs', sum('_f' in p['id'] for p in z['fixed_packs']), 'crates', f.crates, 'chests', sum('_f' in p['id'] for p in z['chests']), 'no room:', left)
    s = json.dumps(d, indent=2, ensure_ascii=False)
    if raw.endswith('\n'): s += '\n'
    open(PATH, 'w', encoding='utf-8', newline='').write(s.replace('\n', '\r\n') if '\r\n' in raw else s)


if __name__ == '__main__': main()
