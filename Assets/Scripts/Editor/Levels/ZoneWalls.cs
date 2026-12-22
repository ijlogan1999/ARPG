using System.Collections.Generic;
using DrownedStar.Core.Entities;
using DrownedStar.Core.World;
using UnityEngine;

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
        /// <summary>Height of the walls that need not be cut low.</summary>
        public float Height = 4;
        /// <summary>True when the floor has holes where the map has water.</summary>
        public bool OpenWater;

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
            Block(root, new Vector3(x, h / 2 - 0.25f, z), new Vector3(s, h + 0.5f, s), body);
            Block(root, new Vector3(x, h + Cap / 2, z), new Vector3(s, Cap, s), cap);
            if (low) return;
            Face(c, r + 1, 0, -1, 180);
            Face(c - 1, r, -1, 0, 270);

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
