using System;
using System.Collections.Generic;
using DrownedStar.Core.Entities;
using DrownedStar.Core.World;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DrownedStar.Editor.Levels
{
    /// <summary>A house of the map: which '#' cells are its walls and which cells are rooms. Cells count from the north-west.</summary>
    public sealed class Building
    {
        public int Submap;
        public RectInt Walls;
        public RectInt[] Rooms = new RectInt[0];
        /// <summary>Kit walls seen from the street and from inside.</summary>
        public string[] Outside = { "Town/EN_Harbor_Wall_Clapboard_Plain" }, Inside = { "Town/EN_Harbor_Wall_Plaster_Plain" };
        /// <summary>Material of the wall's body, seen where a wall is cut low.</summary>
        public string Body = "M_wood_dark";
        public string Floor = "Town/EN_Harbor_Floor_Wood_4x4";
        /// <summary>Material on top of the walls.</summary>
        public string Cap = "M_roof_shingle";
        /// <summary>
        /// Thin walls. Where a wall must be low so that the camera sees over it, the room's floor runs on through its cell to a
        /// low rail, and <see cref="Alcove"/> puts something there: (dresser, x, z, room lies east, room lies north).
        /// </summary>
        public Action<SetDresser, float, float, bool, bool> Alcove;
        /// <summary>Height of the walls that need not be cut low.</summary>
        public float Height = 4;
        /// <summary>True when the floor has holes where the map has water.</summary>
        public bool OpenWater;

        /// <summary>The buildings that share walls with this one, for the floor of an alcove.</summary>
        public Building[] Siblings;

        /// <summary>First and last column and row, both included.</summary>
        public static RectInt Cells(int c0, int r0, int c1, int r1) => new RectInt(c0, r0, c1 - c0 + 1, r1 - r0 + 1);
    }

    /// <summary>
    /// Puts up the walls of buildings. A wall that would stand between the camera and a place to walk is cut off at waist
    /// height (LEVELS 7); all others are full height.
    /// </summary>
    internal static class ZoneWalls
    {
        private const float Low = 1.05f, Cap = 0.1f, FaceOffset = 0.3f, FloorLift = 0.03f;

        /// <summary>True when the cell is a wall of a building and not land.</summary>
        public static bool IsWall(ZoneLook look, ZoneMap map, int submap, int c, int r)
        {
            if (map[c, r] != '#') return false;
            foreach (Building b in look.Buildings) if (b.Submap == submap && b.Walls.Contains(new Vector2Int(c, r))) return true;
            return false;
        }

        /// <summary>Builds everything of one submap.</summary>
        public static void Build(ZoneLook look, ZoneMap map, int submap, SetDresser dresser, Transform level)
        {
            var root = new GameObject("Buildings " + map.Id).transform;
            root.SetParent(level);
            var done = new HashSet<Vector2Int>();
            foreach (Building b in look.Buildings)
            {
                if (b.Submap != submap) continue;
                Material body = ZoneTerrain.Triplanar(b.Body), cap = ZoneTerrain.Triplanar(b.Cap);
                foreach (Vector2Int cell in b.Walls.allPositionsWithin)
                    if (map[cell.x, cell.y] == '#' && done.Add(cell)) Wall(b, map, cell.x, cell.y, dresser, root, body, cap);
                foreach (RectInt room in b.Rooms)
                    foreach (Vector2Int cell in room.allPositionsWithin)
                    {
                        if (!map.IsWalkable(cell.x, cell.y) && map[cell.x, cell.y] != 'o') continue;
                        if (b.OpenWater && map[cell.x, cell.y] == ',') continue;
                        Position3 p = map.Center(cell.x, cell.y);
                        dresser.Put(b.Floor, (float)p.X, FloorLift, (float)p.Z, 0, 1, false);
                    }
            }
        }

        private static void Wall(Building b, ZoneMap map, int c, int r, SetDresser dresser, Transform root, Material body, Material cap)
        {
            Position3 p = map.Center(c, r);
            float x = (float)p.X, z = (float)p.Z, s = map.CellSize;
            // The camera looks along +x +z: what lies east and north of the wall is behind it.
            bool low = map.IsWalkable(c + 1, r) || map.IsWalkable(c, r - 1) || map.IsWalkable(c + 1, r - 1);
            float h = low ? Low : b.Height;
            if (b.Alcove != null) { Thin(b, map, c, r, low, dresser, root, body, cap); if (!low) Faces(); return; }
            Block(root, new Vector3(x, h / 2 - 0.25f, z), new Vector3(s, h + 0.5f, s), body);
            Block(root, new Vector3(x, h + Cap / 2, z), new Vector3(s, Cap, s), cap);
            if (!low) Faces();

            void Faces()
            {
                Face(c, r + 1, 0, -1, 180);
                Face(c - 1, r, -1, 0, 270);
            }

            void Face(int nc, int nr, int dx, int dz, float yaw)
            {
                if (!map.IsWalkable(nc, nr)) return;
                bool inside = false;
                foreach (RectInt room in b.Rooms) inside |= room.Contains(new Vector2Int(nc, nr));
                string[] from = inside ? b.Inside : b.Outside;
                float reach = s / 2 + FaceOffset;
                dresser.Put(from[(c + r) % from.Length], x + dx * reach, 0, z + dz * reach, yaw, 1, false);
            }
        }

        private const float Thick = 0.4f;

        private static bool IsLow(ZoneMap map, int c, int r) => map[c, r] == '#' && (map.IsWalkable(c + 1, r) || map.IsWalkable(c, r - 1) || map.IsWalkable(c + 1, r - 1));

        private static void Thin(Building b, ZoneMap map, int c, int r, bool low, SetDresser dresser, Transform root, Material body, Material cap)
        {
            Position3 p = map.Center(c, r);
            float x = (float)p.X, z = (float)p.Z, s = map.CellSize, h = low ? Low : b.Height, off = s / 2 - Thick / 2;
            if (!low) Block(root, new Vector3(x, -0.03f, z), new Vector3(s, 0.1f, s), ZoneTerrain.Triplanar("M_canvas_dark")); // nothing to see behind the walls
            bool any = false;
            foreach ((int dx, int dz) in new[] { (-1, 0), (0, -1), (1, 0), (0, 1) })
            {
                int nc = c + dx, nr = r - dz;
                bool room = map.IsWalkable(nc, nr) || map[nc, nr] == 'o';
                // Low: closed towards everything that is not the room it opens to. Tall: a skin where a room looks at it.
                bool wall = low ? (room ? dx < 0 || dz < 0 : !IsLow(map, nc, nr)) : room && (dx < 0 || dz < 0);
                if (!wall) continue;
                any = true;
                Vector3 size = dx != 0 ? new Vector3(Thick, h, s) : new Vector3(s, h, Thick), at = new Vector3(x + dx * off, h / 2, z + dz * off);
                Block(root, at, size, body);
                Block(root, new Vector3(at.x, h + Cap / 2, at.z), size + new Vector3(0.08f, Cap - h, 0.08f), cap);
            }
            if (!low)
            {
                if (!any && map.IsWalkable(c - 1, r + 1)) // the post in a corner of two tall walls
                {
                    Block(root, new Vector3(x - off, h / 2, z - off), new Vector3(Thick, h, Thick), body);
                    Block(root, new Vector3(x - off, h + Cap / 2, z - off), new Vector3(Thick + 0.08f, Cap, Thick + 0.08f), cap);
                }
                return;
            }
            dresser.Put(FloorNear(b, map, c, r), x, FloorLift, z, 0, 1, false);
            bool east = Open(c + 1, r), north = Open(c, r - 1);
            if (east || north) b.Alcove(dresser, x, z, east, north);

            bool Open(int nc, int nr) => map.IsWalkable(nc, nr) || map[nc, nr] == 'o';
        }

        // The floor of the room that the alcove belongs to: two buildings share these walls, one with stone and one with wood.
        private static string FloorNear(Building b, ZoneMap map, int c, int r)
        {
            foreach ((int dc, int dr) in new[] { (1, 0), (0, -1), (1, -1) })
                foreach (Building other in b.Siblings ?? new[] { b })
                    foreach (RectInt room in other.Rooms)
                        if (other.Submap == b.Submap && map.IsWalkable(c + dc, r + dr) && room.Contains(new Vector2Int(c + dc, r + dr))) return other.Floor;
            return b.Floor;
        }

        private static void Block(Transform root, Vector3 at, Vector3 size, Material material)
        {
            GameObject go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            Object.DestroyImmediate(go.GetComponent<Collider>()); // the map's blockers do that
            go.name = "Wall";
            go.transform.SetParent(root);
            go.transform.position = at;
            go.transform.localScale = size;
            go.GetComponent<Renderer>().sharedMaterial = material;
            go.isStatic = true;
        }
    }
}
