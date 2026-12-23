"""Walks the main route and the side branches of every zone and measures how long nothing happens (Ian's playtest: "too empty or too big").

A walker follows the shortest way over the map at walking speed. Something happens when a pack comes within 12 m or a chest,
paper, person, waystone, lamp, breakable, quest place, stair or exit within 7 m. Random packs are thrown 20 times with the
game's own rule. Prints the longest and the average stretch between two such moments per zone.

  python tools/pacing/pacing.py [--speed 5] [--gaps]
"""
import argparse, heapq, json, math, os, random, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
PACK, THING, LIMIT = 12.0, 7.0, 6.0

# Main routes (LEVELS.md, "Critical path") as places in walking order: (submap index, x, z). Side branches start and end anywhere.
ROUTES = {
    'z00a_museum_ruin': ([(0, 66, 10), (0, 70, 14), (0, 66, 42), (0, 46, 34), (0, 22, 38), (0, 22, 66), (0, 50, 70), (0, 90, 70), (0, 110, 66), (0, 110, 42), (0, 122, 18), (1, 110, 22), (1, 102, 46), (1, 46, 54), (1, 22, 46), (1, 22, 18)],
                         {'reading room': [(1, 70, 50), (1, 70, 34), (1, 78, 18)], 'antiquities corner': [(0, 22, 38), (0, 14, 22)]}),
    'z01_rail_cut': ([(0, 18, 54), (0, 98, 42), (0, 146, 70), (0, 158, 42), (0, 246, 46), (0, 258, 46)],
                     {'culvert': [(0, 98, 42), (0, 134, 26), (0, 158, 42)], 'south ditch': [(0, 62, 42), (0, 70, 18)], 'marsh': [(0, 198, 42), (0, 238, 26)]}),
    'z01b_tide_marsh': ([(0, 6, 66), (0, 50, 46), (0, 94, 66), (0, 134, 66), (0, 162, 50), (0, 186, 38), (0, 226, 50), (0, 226, 66), (0, 302, 66)],
                        {'south shore': [(0, 46, 46), (0, 50, 26)], 'under the hill': [(0, 98, 70), (0, 110, 82)], 'third creek': [(0, 202, 38), (0, 202, 82)], 'last flat': [(0, 278, 66), (0, 278, 26)]}),
    'z02_saltworks': ([(0, 30, 102), (0, 30, 94), (0, 58, 94), (0, 102, 78), (0, 142, 78), (0, 202, 74), (0, 254, 46)],
                      {'net-loft': [(0, 30, 94), (0, 26, 50), (0, 86, 38)], 'causeway': [(0, 214, 70), (0, 170, 54), (0, 154, 30), (0, 234, 6)], 'gunmen': [(0, 142, 78), (0, 142, 90), (0, 206, 94)]}),
    'z02b_lighthouse': ([(0, 34, 6), (0, 62, 14), (0, 78, 26), (0, 110, 34), (0, 118, 50)], {'east shore': [(0, 110, 34), (0, 134, 26), (0, 142, 22)]}),
    'z03_hollow_fields': ([(0, 42, 110), (0, 26, 94), (0, 18, 62), (0, 82, 70), (0, 162, 26), (0, 138, 14), (0, 186, 90), (0, 210, 74), (0, 246, 86), (0, 258, 66), (0, 262, 46)],
                          {'north field': [(0, 42, 106), (0, 102, 102), (0, 138, 98), (0, 186, 90)], 'south pasture': [(0, 82, 70), (0, 38, 38), (0, 82, 34), (0, 114, 50)], 'far east': [(0, 222, 46), (0, 230, 22), (0, 250, 26)]}),
    'z04_st_brine': ([(0, 22, 82), (0, 98, 86), (0, 98, 42), (0, 70, 54), (0, 82, 14), (0, 158, 22), (0, 218, 14), (1, 54, 62), (1, 78, 54), (1, 134, 54), (1, 150, 26), (1, 242, 54), (1, 250, 30)],
                     {'graveyard': [(0, 98, 86), (0, 166, 78), (0, 194, 54), (0, 166, 38)], 'south crypt': [(1, 78, 54), (1, 74, 30), (1, 122, 6), (1, 166, 14)]}),
    'z05_cistern': ([(0, 26, 82), (0, 94, 74), (0, 118, 66), (0, 130, 46), (0, 170, 18), (0, 198, 26), (0, 198, 38)],
                    {'phonograph': [(0, 94, 58), (0, 74, 30), (0, 70, 22), (0, 102, 14), (0, 154, 26)], 'smugglers': [(0, 70, 22), (0, 30, 26), (0, 34, 54)]}),
}
# Quiet on purpose: (zone, submap, x, z, radius): why.
QUIET = {
    'z00a_museum_ruin': [(1, 22, 24, 12, 'the last steps to the stone')],
    'z02b_lighthouse': [(0, 118, 48, 10, 'the stair before the Wreck-Captain')],
    'z03_hollow_fields': [(0, 258, 56, 14, 'the last rows before the well')],
    'z04_st_brine': [(0, 74, 50, 14, 'the Lady Chapel: a lamp to rest at'), (1, 226, 44, 26, 'the old chapel before the Deacon')],
    'z05_cistern': [(0, 192, 28, 16, 'the door of the Tide-Bishop')],
}


class Zone:
    def __init__(self, z):
        self.z = z
        self.maps = [s['layout_ascii'] for s in z['submaps']]
        self.ids = [s['id'] for s in z['submaps']]

    def walk(self, m, c, r):
        g = self.maps[m]
        return 0 <= r < len(g) and 0 <= c < len(g[r]) and g[r][c] not in ' #~ToR'

    def cell(self, m, x, z): return int(x // 4), len(self.maps[m]) - 1 - int(z // 4)
    def at(self, m, c, r): return c * 4 + 2.0, (len(self.maps[m]) - r - 1) * 4 + 2.0

    def path(self, m, a, b):
        s, e = self.near(m, *self.cell(m, *a)), self.near(m, *self.cell(m, *b))
        best, came, q = {s: 0}, {}, [(0, s)]
        while q:
            d, u = heapq.heappop(q)
            if u == e: break
            if d > best[u] + 1e-9 + math.dist(u, e): continue
            for dc in (-1, 0, 1):
                for dr in (-1, 0, 1):
                    v = (u[0] + dc, u[1] + dr)
                    if v == u or not self.walk(m, *v): continue
                    if dc and dr and not (self.walk(m, u[0] + dc, u[1]) and self.walk(m, u[0], u[1] + dr)): continue
                    n = best[u] + math.hypot(dc, dr)
                    if n < best.get(v, 1e9) - 1e-9:
                        best[v] = n; came[v] = u
                        heapq.heappush(q, (n + math.dist(v, e), v))
        if e not in best: raise SystemExit(f'{self.z["id"]}: no way {a} -> {b}')
        out = [e]
        while out[-1] != s: out.append(came[out[-1]])
        return [self.at(m, *p) for p in reversed(out)]

    def near(self, m, c, r):
        return min(((c + i, r + j) for i in range(-3, 4) for j in range(-3, 4) if self.walk(m, c + i, r + j)), key=lambda p: math.dist(p, (c, r)))

    def things(self):
        """Fixed points of interest: (submap, x, z, reach, name)."""
        out, z = [], self.z
        def add(key, reach, name):
            for x in z.get(key) or []:
                if x.get('lore_id', 1) is None: continue  # an empty slot
                out.append((self.ids.index(x['submap']), *x['pos_m'], reach, x.get(name) or key))
        add('fixed_packs', PACK, 'id'); add('elite_packs', PACK, 'id'); add('bosses', PACK, 'enemy')
        for k in ('chests', 'secrets', 'lore', 'waypoints', 'havens', 'quest_markers', 'stairs', 'exits', 'breakables'): add(k, THING, 'id')
        add('hub_npcs', THING, 'npc')
        for w in z.get('walkers') or []: out.append((self.ids.index(w['submap']), *w['path'][0]['pos_m'], THING, w['npc']))
        return out

    def random_packs(self, rng):
        n = (self.z.get('random_packs') or {}).get('count', 0)
        keep = [t for t in self.things() if t[3] == PACK] + [(self.ids.index(x['submap']), *x['pos_m']) for k in ('waypoints', 'havens', 'entrances') for x in self.z.get(k) or []]
        cells = [len(m) * len(m[0]) for m in self.maps]
        out, left = [], n
        for m in range(len(self.maps)):
            count = left if m == len(self.maps) - 1 else round(n * cells[m] / sum(cells)); left -= count
            free = [self.at(m, c, r) for r in range(len(self.maps[m])) for c in range(len(self.maps[m][0]))
                    if all(self.walk(m, c + i, r + j) for i in (-1, 0, 1) for j in (-1, 0, 1)) and all(k[0] != m or math.dist(self.at(m, c, r), k[1:3]) >= 20 for k in keep)]
            while count > 0 and free:
                p = rng.choice(free); count -= 1
                out.append((m, *p, PACK, 'random'))
                free = [f for f in free if math.dist(f, p) >= 10]
        return out

    def route(self, stops):
        legs = []
        for a, b in zip(stops, stops[1:]):
            if a[0] == b[0]: legs += [(a[0], *p) for p in self.path(a[0], a[1:], b[1:])]
        # half-metre steps
        out = []
        for (m, x, z), (n, u, v) in zip(legs, legs[1:]):
            if m != n: continue
            k = max(1, int(math.dist((x, z), (u, v)) * 2))
            out += [(m, x + (u - x) * i / k, z + (v - z) * i / k) for i in range(k)]
        return out + legs[-1:]


def quiet(zone, p):
    return any(m == p[0] and math.dist((x, z), p[1:]) <= r for m, x, z, r, _ in QUIET.get(zone, []))


def gaps(zone, steps, things, speed):
    """Seconds walked between two moments, with where the stretch ends; quiet stretches do not count."""
    seen, out, dist, last = set(), [], 0.0, None
    for p in steps:
        if last is not None and last[0] == p[0] and not quiet(zone, p): dist += math.dist(last[1:], p[1:])
        last = p
        new = [i for i, t in enumerate(things) if i not in seen and t[0] == p[0] and math.dist(t[1:3], p[1:]) <= t[3]]
        if new:
            seen.update(new)
            out.append((dist / speed, p)); dist = 0.0
    out.append((dist / speed, steps[-1]))
    return out


def measure(z, speed, runs=20):
    zone, (main, sides) = Zone(z), ROUTES[z['id']]
    fixed, rows = zone.things(), []
    for name, stops in [('main', main)] + list(sides.items()):
        steps = zone.route(stops)
        length = sum(math.dist(a[1:], b[1:]) for a, b in zip(steps, steps[1:]) if a[0] == b[0])
        sure = gaps(z['id'], steps, fixed, speed)
        typical = [gaps(z['id'], steps, fixed + zone.random_packs(random.Random(s)), speed) for s in range(runs)]
        rows.append((name, length, max(g for g, _ in sure), sum(max(g for g, _ in t) for t in typical) / runs,
                     sum(sum(g for g, _ in t) / len(t) for t in typical) / runs, sure))
    return rows


def main():
    a = argparse.ArgumentParser(); a.add_argument('--speed', type=float, default=5.0); a.add_argument('--gaps', action='store_true')
    a = a.parse_args()
    d = json.load(open(os.path.join(ROOT, 'Assets/Data/zones.json'), encoding='utf-8'))
    bad = 0
    print(f'{"zone":18}{"route":15}{"metres":>7}{"walk s":>8}{"longest without random packs":>30}{"longest (typical)":>19}{"average":>9}')
    for z in d['zones']:
        if z['id'] not in ROUTES: continue
        for name, length, worst, typical, mean, sure in measure(z, a.speed):
            print(f'{z["id"]:18}{name:15}{length:7.0f}{length / a.speed:8.0f}{worst:30.1f}{typical:19.1f}{mean:9.1f}')
            bad += name == 'main' and worst > LIMIT
            if a.gaps:
                for g, p in sure:
                    if g > LIMIT: print(f'      {g:.1f} s ending at {p[0]}:({p[1]:.0f}, {p[2]:.0f})')
    print('main routes over', LIMIT, 's:', bad)
    return 0


if __name__ == '__main__': sys.exit(main())
