using System.Collections.Generic;
using DrownedStar.Core.World;
using UnityEngine;

namespace DrownedStar.Editor.Levels
{
    // The Miskatonic Museum twice: one floor plan (zones.json z00a and z00m), one list of furniture, two states.
    public sealed partial class ZoneLook
    {
        private const float Up = (float)ZoneMap.SubmapSpacing;

        private static ZoneLook Museum(bool ruined)
        {
            string end = ruined ? "_Ruin" : "";
            string[] Kit(params string[] walls) => System.Array.ConvertAll(walls, w => "Museum/EN_Museum_Wall_" + w + end);
            string[] rooms = Kit("Painting", "Plain", "Sconce", "Painting", "Plain"), outer = Kit("Window", "Painting", "Window", "Sconce", "Plain");
            string body = ruined ? "M_mahogany_rotten" : "M_mahogany", marble = "Museum/EN_Museum_Floor_Marble" + end + "_4x4", parquet = "Museum/EN_Museum_Floor_Parquet" + end + "_4x4";
            Building Part(int submap, RectInt walls, string[] faces, string floor, params RectInt[] inside) =>
                new Building { Submap = submap, Walls = walls, Rooms = inside, Outside = faces, Inside = faces, Body = body, Cap = "M_canvas_dark", Floor = floor };
            var ground = new GroundLook { Ground = "M_cobble_wet", Patch = "M_mud", Road = "M_cobble_wet", Cliff = "M_cobble_wet", CliffHeight = 0 };
            var roof = new GroundLook { Ground = "M_roof_shingle", Patch = "M_roof_shingle", Road = "M_roof_shingle", Cliff = "M_roof_shingle", CliffHeight = 0 };
            return new ZoneLook
            {
                Ground = ground, Below = roof, BelowDarker = 0, BelowSun = ruined ? 0.5f : 1, Cave = ruined,
                PuddlesBelow = 0, Puddles = 0,
                Exposure = ruined ? 3.0f : 3.5f, SunLux = ruined ? 19 : 42, SunKelvin = ruined ? 7500 : 3600, SunFilter = Hex(ruined ? "9FB6B4" : "F2E2C4"), SunElevation = 55, SunAzimuth = 210,
                SkyTop = new Color(0.10f, 0.14f, 0.18f), SkyMiddle = new Color(0.15f, 0.19f, 0.21f), SkyBottom = new Color(0.05f, 0.06f, 0.06f), SkyExposure = ruined ? 5.6f : 6.8f,
                FogDistance = ruined ? 55 : 160, FogHeight = 8, FogColor = Hex(ruined ? "5E6F66" : "8A8272"),
                Buildings = new[]
                {
                    Part(0, Building.Cells(23, 2, 32, 2), outer, marble), Part(0, Building.Cells(1, 3, 10, 3), outer, marble), Part(0, Building.Cells(32, 3, 32, 20), outer, marble),
                    Part(1, Building.Cells(1, 2, 10, 2), outer, marble), Part(1, Building.Cells(11, 3, 29, 3), outer, marble), Part(1, Building.Cells(29, 4, 29, 15), outer, marble),
                    // Stone where many people walk, wood in the galleries.
                    Part(0, Building.Cells(0, 0, 33, 23), rooms, marble, Building.Cells(15, 20, 18, 22), Building.Cells(16, 19, 17, 19), Building.Cells(12, 11, 21, 18), Building.Cells(10, 14, 11, 15),
                        Building.Cells(24, 15, 31, 20), Building.Cells(27, 13, 28, 14), Building.Cells(22, 16, 23, 17), Building.Cells(24, 3, 31, 12)),
                    Part(0, Building.Cells(0, 0, 33, 23), rooms, parquet, Building.Cells(2, 12, 9, 18), Building.Cells(5, 10, 6, 11), Building.Cells(2, 4, 9, 9), Building.Cells(10, 6, 11, 7),
                        Building.Cells(12, 5, 22, 7), Building.Cells(23, 6, 23, 6)),
                    Part(1, Building.Cells(0, 0, 30, 18), rooms, parquet, Building.Cells(23, 9, 28, 14), Building.Cells(25, 8, 26, 8), Building.Cells(11, 4, 28, 7), Building.Cells(17, 8, 17, 9),
                        Building.Cells(13, 10, 20, 14), Building.Cells(10, 5, 10, 6), Building.Cells(2, 3, 9, 9), Building.Cells(5, 10, 6, 11), Building.Cells(2, 12, 8, 17), Building.Cells(12, 10, 12, 14)),
                },
                CoverCell = (s, map, c, r) => Exhibit(s, map, c, r, end),
                FloorCell = ruined ? Decay : (System.Action<SetDresser, ZoneMap, int, int, System.Random>)null,
                SetPieces = s => { Furniture(s, end); if (ruined) RuinLights(s); else HouseLights(s); },
            };
        }

        // What stands on an 'o' cell. The great stair takes four of them.
        private static void Exhibit(SetDresser s, ZoneMap map, int c, int r, string end)
        {
            var p = map.Center(c, r);
            float x = (float)p.X, z = (float)p.Z;
            void Put(string piece, float yaw) => s.Put("Museum/" + piece + end, x, 0.03f, z, yaw, 1, false);
            string[] cases = { "PR_Museum_Case_Urns", "PR_Museum_Case_Bones", "PR_Museum_Case_Mummy" };
            if (map.OffsetZ > 0)
            {
                if (r == 12 || (r > 12 && c == 7)) Put("PR_Museum_Bookcase", r == 12 ? 90 : 0);
                else if (r < 9 && c < 10) Put(c == 4 ? "PR_Museum_Bookcase" : cases[r % 3], 0);
                else Put(cases[c / 4 % 3], 0);
            }
            else if (c == 16 && r == 11) s.Put("Museum/EN_Museum_GrandStair" + end, 68, 0.03f, 48, 180, 1, false);
            else if ((c == 16 || c == 17) && (r == 11 || r == 12)) { }
            else if (c == 27 && r == 9) s.Put("Museum/PR_Museum_Whale" + end, 111.4f, 0.03f, 58, 0, 0.8f, false);
            else if (c == 28 && r == 9) { }
            else if ((c == 22 || c == 23) && r >= 16) s.Put("Museum/PR_Museum_Rubble", x, 0.03f, z, c * 70 + r * 130, 1.15f, false);
            else if (r == 12) Put("PR_Museum_Statue", 180);
            else Put(cases[(c + r) % 3], 0);
        }

        private static void Decay(SetDresser s, ZoneMap map, int c, int r, System.Random rng)
        {
            var p = map.Center(c, r);
            float x = (float)p.X + (float)rng.NextDouble() * 2 - 1, z = (float)p.Z + (float)rng.NextDouble() * 2 - 1;
            if (rng.NextDouble() < 0.42) s.Put("Museum/PR_Museum_Debris", x, 0.03f, z, rng.Next(360), 0.8f + (float)rng.NextDouble() * 0.5f, false);
            bool wallX = !map.IsWalkable(c - 1, r) || !map.IsWalkable(c + 1, r), wallZ = !map.IsWalkable(c, r - 1) || !map.IsWalkable(c, r + 1);
            if (!wallX || !wallZ || rng.NextDouble() > 0.6) return;
            float dx = map.IsWalkable(c + 1, r) ? -1.3f : 1.3f, dz = map.IsWalkable(c, r - 1) ? -1.3f : 1.3f;
            s.Put("Museum/PR_Museum_Growth", (float)p.X + dx, 0, (float)p.Z + dz, rng.Next(360), 0.8f + (float)rng.NextDouble() * 0.6f, false);
        }

        private static void Furniture(SetDresser s, string end)
        {
            bool ruined = end != "";
            s.Put("Museum/EN_Museum_ServiceStair" + end, 126.2f, 0.03f, 19.4f, 180);
            // The way down on the upper floor: a dark well with a rail around it.
            s.Box("M_ooze_black", 110, Up + 25.2f, 2.2f, 0.02f, 3.6f, 0, 0.05f, false);
            foreach (float x in new[] { 108.7f, 111.3f }) s.Box(ruined ? "M_mahogany_rotten" : "M_mahogany", x, Up + 25.2f, 0.12f, 0.9f, 3.8f);
            s.Box(ruined ? "M_mahogany_rotten" : "M_mahogany", 110, Up + 27.1f, 2.7f, 0.9f, 0.12f);
            // Front desk, and the long red runner to the great stair.
            s.Counter(74.4f, 9, 4, 90);
            Rug(s, 66, 12, 2.6f, 14, ruined);
            Rug(s, 68, 31.5f, 2.6f, 21, ruined);
            foreach ((float x, float z, float w, float d) in new[]
            {
                (22f, 34f, 7f, 16f), (24f, 56f, 9f, 6f), (70f, 70f, 34f, 2.4f), (112f, 45f, 16f, 4f), (112f, 26f, 8f, 10f),
                (102f, Up + 28f, 7f, 14f), (78f, Up + 48f, 52f, 2.8f), (66f, Up + 32f, 18f, 4f), (22f, Up + 48f, 8f, 14f), (22f, Up + 14f, 9f, 9f),
            }) Rug(s, x, z, w, d, ruined);
            if (ruined)
            {
                s.Put("Museum/PR_Museum_Chandelier_Ruin", 74, 0.03f, 34, 40, 1.15f);
                s.Put("Museum/PR_Museum_Bookcase_Ruin", 82, Mathf.Epsilon, Up + 53.4f, 0, 1, true);
                return;
            }
            foreach (float x in new[] { 61.6f, 74.4f }) s.Put("Museum/PR_Museum_Clock", x, 0.03f, 18.4f, 180);
            foreach ((float x, float z, float yaw) in new[] { (58f, 24f, 0f), (78f, 24f, 0f), (56f, 68.2f, 0f), (84f, 74.4f, 0f), (112f, 47f, 0f), (108f, Up + 54.6f, 0f), (74f, Up + 45f, 0f) }) s.Put("Museum/PR_Museum_Bench", x, 0.03f, z, yaw);
            foreach ((float x, float z, float yaw) in new[] { (62f, 43f, 0f), (74f, 43f, 0f), (106f, 53.4f, 0f), (112f, 53.4f, 0f), (117f, 53.4f, 0f) }) s.Put("Museum/PR_Museum_Rope", x, 0.03f, z, yaw);
            foreach ((float x, float z) in new[] { (51f, Up + 33f), (35f, Up + 57f) }) s.Put("Museum/PR_Museum_Globe", x, 0.03f, z);
            // The shop in the east of the hall, the archivist's desk in the west.
            s.Counter(82, 27.4f, 5); s.Shelf(82, 23.2f, 5);
            s.Counter(51.4f, 34, 3.4f, 90);
        }

        // A carpet with a border. In the ruin it lies in dirty strips that have shifted.
        private static void Rug(SetDresser s, float x, float z, float w, float d, bool ruined)
        {
            if (!ruined)
            {
                s.Box("M_gilt", x, z, w, 0.012f, d, 0, 0.045f, false);
                s.Box("M_velvet_red", x, z, w - 0.3f, 0.02f, d - 0.3f, 0, 0.05f, false);
                return;
            }
            bool along = d >= w;
            float length = along ? d : w, width = along ? w : d;
            int n = Mathf.Max(2, Mathf.RoundToInt(length / 3.4f));
            for (int i = 0; i < n; i++)
            {
                if ((i * 7 + (int)(x + z)) % 5 == 0) continue; // rotted away
                float at = (i + 0.5f) * length / n - length / 2, piece = length / n * (0.72f + (i * 13 % 7) * 0.035f), shift = ((i * 5 + 2) % 7 - 3) * 0.07f, turn = ((i * 11) % 7 - 3) * 2.2f;
                s.Box("M_wool_coat", along ? x + shift : x + at, along ? z + at : z + shift, along ? width : piece, 0.014f, along ? piece : width, turn, 0.045f, false);
                s.Box("M_leather_worn", along ? x + shift : x + at, along ? z + at : z + shift, (along ? width : piece) - 0.35f, 0.02f, (along ? piece : width) - 0.35f, turn, 0.048f, false);
            }
        }

        private static void HouseLights(SetDresser s)
        {
            foreach ((float x, float z, bool shadow) in new[]
            {
                (68f, 13f, false), (56f, 30f, false), (68f, 30f, true), (82f, 30f, false), (54f, 46f, false), (82f, 46f, false), (42f, 36f, false),
                (14f, 26f, false), (32f, 26f, false), (14f, 40f, false), (32f, 40f, false), (24f, 54f, false), (14f, 66f, false), (32f, 72f, false),
                (54f, 70f, false), (72f, 70f, false), (88f, 70f, false), (104f, 76f, false), (122f, 76f, false), (104f, 52f, false), (122f, 52f, false), (112f, 64f, true),
                (112f, 38f, false), (104f, 26f, false), (122f, 24f, false),
                (102f, Up + 24f, false), (112f, Up + 34f, false), (54f, Up + 52f, false), (72f, Up + 52f, false), (90f, Up + 52f, false), (108f, Up + 52f, false), (70f, Up + 40f, false),
                (60f, Up + 26f, false), (78f, Up + 26f, false), (14f, Up + 54f, false), (32f, Up + 50f, false), (24f, Up + 32f, false), (14f, Up + 20f, false), (28f, Up + 10f, true),
            }) s.Lamp(x, 3.5f, z, 2500, 5600, 14.5f, 0, shadow);
        }

        // Hardly a lamp still burns; upstairs something else gives light.
        private static void RuinLights(SetDresser s)
        {
            s.Put("Props/PR_Lantern_Kerosene", 72.2f, 0.03f, 15.4f, 40, 1.3f, false);
            s.Lamp(72.2f, 1.2f, 15.2f, 1900, 4200, 12, 0.12f, true);
            foreach ((float x, float z) in new[] { (54f, 46f), (34f, 38f), (12f, 74f), (62f, 72f), (102f, 74f), (122f, 50f), (122f, 26f), (104f, Up + 36f), (66f, Up + 54f), (56f, Up + 30f), (30f, Up + 56f) })
                s.Lamp(x, 2.4f, z, 1900, 3000, 11, 0.3f);
            foreach ((float x, float z) in new[] { (84f, 44f), (14f, 34f), (78f, 70f), (106f, 60f), (94f, Up + 50f), (34f, Up + 46f) }) s.Hue(x, 0.8f, z, 900, 9);
            s.Hue(22, 2.2f, Up + 15, 9000, 20);
            s.Hue(24, 1.6f, Up + 32, 2200, 13);
        }
    }
}
