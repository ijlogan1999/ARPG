using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.World;
using DrownedStar.Game.World;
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
                new Building { Submap = submap, Walls = walls, Rooms = inside, Outside = faces, Inside = faces, Body = body, Cap = body, Floor = floor, Alcove = (s, x, z, east, north) => Alcove(s, x, z, east, north, end) };
            var ground = new GroundLook { Ground = "M_cobble_wet", Patch = "M_mud", Road = "M_cobble_wet", Cliff = "M_cobble_wet", CliffHeight = 0 };
            var roof = new GroundLook { Ground = "M_roof_shingle", Patch = "M_roof_shingle", Road = "M_roof_shingle", Cliff = "M_roof_shingle", CliffHeight = 0 };
            var look = new ZoneLook
            {
                Ground = ground, Below = roof, BelowDarker = 0, BelowSun = ruined ? 0.5f : 1, Cave = ruined,
                PuddlesBelow = 0, Puddles = 0,
                Exposure = ruined ? 3.0f : 3.5f, SunLux = ruined ? 19 : 20, SunKelvin = ruined ? 7500 : 3600, SunFilter = Hex(ruined ? "9FB6B4" : "F2E2C4"), SunElevation = 55, SunAzimuth = 210,
                SkyTop = new Color(0.10f, 0.14f, 0.18f), SkyMiddle = new Color(0.15f, 0.19f, 0.21f), SkyBottom = new Color(0.05f, 0.06f, 0.06f), SkyExposure = ruined ? 5.6f : 6.1f,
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
                SetPieces = s => { Furniture(s, end); Exhibits(s, end); Skeletons(s, end); if (ruined) { Curtains(s); RuinLights(s); } else { HouseLights(s); Visitors(s); } },
            };
            foreach (Building b in look.Buildings) b.Siblings = look.Buildings;
            return look;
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
                else Put(c / 4 % 3 == 2 && r % 2 == 1 ? "PR_Museum_Case_Priest" : cases[c / 4 % 3], 0);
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
            // The ceiling came down in places, not everywhere.
            float fell = Mathf.PerlinNoise(c * 0.43f + 3.7f, r * 0.43f + 9.1f);
            bool wallX = !map.IsWalkable(c - 1, r) || !map.IsWalkable(c + 1, r), wallZ = !map.IsWalkable(c, r - 1) || !map.IsWalkable(c, r + 1);
            double roll = rng.NextDouble();
            float size = 0.8f + (float)rng.NextDouble() * 0.45f;
            if ((wallX || wallZ) && roll < (fell > 0.5f ? 0.55 : 0.05))
            {
                // Heaps lie along the walls, where the cornice came down with the ceiling, and lean on the wall behind them.
                bool high = wallZ ? !map.IsWalkable(c, r - 1) : !map.IsWalkable(c + 1, r);
                float off = 2f - 0.75f * size;
                if (wallZ) s.Put("Museum/PR_Museum_Debris", (x + (float)p.X) / 2, 0.03f, (float)p.Z + (high ? off : -off), high ? 180 : 0, size, false);
                else s.Put("Museum/PR_Museum_Debris", (float)p.X + (high ? off : -off), 0.03f, (z + (float)p.Z) / 2, high ? 270 : 90, size, false);
            }
            else if (roll < (fell > 0.6f ? 0.35 : 0.02)) s.Put("Museum/PR_Museum_Debris_Small", x, 0.03f, z, rng.Next(360), size, false);
            if (rng.NextDouble() < 0.07) s.Put("Museum/PR_Museum_OozeFlow", x, 0.035f, z, rng.Next(360), 0.7f + (float)rng.NextDouble() * 0.5f, false);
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
            Rug(s, 66, 12, 2.5f, 14, ruined);
            Rug(s, 68, 31.5f, 2.5f, 21, ruined);
            foreach ((float x, float z, float w, float d) in new[]
            {
                (22f, 34f, 7f, 16f), (24f, 56f, 9f, 6f), (70f, 70f, 34f, 2.5f), (112f, 45f, 16f, 4f), (112f, 26f, 8f, 10f),
                (102f, Up + 28f, 7f, 14f), (78f, Up + 48f, 52f, 2.75f), (66f, Up + 32f, 18f, 4f), (22f, Up + 50f, 14f, 8f), (22f, Up + 14f, 9f, 9f),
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

        // Behind the ropes, at the edge the camera looks over: only low things, so that nobody is hidden.
        private static void Alcove(SetDresser s, float x, float z, bool east, bool north, string end)
        {
            bool ruined = end != "";
            int pick = Mathf.Abs((int)(x / 4) * 7 + (int)(z / 4) * 5) % 8;
            float ax = x - (east ? 0.5f : 0), az = z - (north ? 0.5f : 0), yaw = east && !north ? 90 : 0;
            Vector3 along = yaw > 0 ? Vector3.forward : Vector3.right;
            void Put(string piece, float d, float turn = 0, float scale = 1) => s.Put("Museum/" + piece, ax + along.x * d, 0.03f, az + along.z * d, turn, scale, false);
            if (east && north) Put("PR_Museum_Plant" + end, 0, pick * 40);
            else if (pick == 0 || pick == 3 || pick == 5) Put("PR_Museum_Vitrine" + end, 0, yaw);
            else if (pick == 1) { Put("PR_Museum_Plant" + end, -1.3f, 30); if (!ruined) Put("PR_Museum_Bench", 0.4f, yaw); else Put("PR_Museum_Growth", 0.6f, pick * 50, 0.7f); }
            else if (pick == 2 || pick == 6) { Put("PR_Museum_Beast" + end, 0, yaw + (pick == 2 ? 180 : 0), 0.62f); }
            else if (pick == 4) { Put("PR_Museum_Vitrine" + end, -0.5f, yaw, 0.9f); Put(ruined ? "PR_Museum_Debris_Small" : "PR_Museum_Plant", 1.45f, 70, 0.8f); }
            else if (ruined) { Put("PR_Museum_Growth", 0, pick * 50); Put("PR_Museum_Debris_Small", 0.9f, 10); }
            else { Put("PR_Museum_Plant", -1.2f, 0, 0.9f); Put("PR_Museum_Globe", 0, 0, 0.75f); Put("PR_Museum_Plant", 1.2f, 90, 0.9f); }
            // The rope says where the room ends.
            string rope = "Museum/PR_Museum_Rope" + end;
            for (int i = -1; i <= 1; i += 2)
            {
                int turn = ruined && pick % 2 == 0 ? 180 : 0;
                if (east) s.Put(rope, x + 1.75f, 0.03f, z + i, 90 + turn, 1, false);
                if (north) s.Put(rope, x + i, 0.03f, z + 1.75f, turn, 1, false);
            }
        }

        // Along the tall walls and in the middle of the rooms; solid. The same things in both states of the house.
        private static void Exhibits(SetDresser s, string end)
        {
            void Put(string piece, float x, float z, float yaw, bool up = false) => s.Put("Museum/PR_Museum_" + piece + end, x, 0.03f, z + (up ? Up : 0), yaw);
            // Great hall
            foreach (float x in new[] { 52f, 61.5f, 74.5f, 84f }) Put("Bust", x, 51.1f, 180);
            foreach (float x in new[] { 49.2f, 87f }) Put("Plant", x, 51f, 40);
            Put("Armour", 87, 36, 270); Put("Armour", 87, 44, 270); Put("Plant", 87, 21, 10);
            Put("Beast", 83, 39.6f, 90);
            // Antiquities, burial room, the corridor behind the hall
            Put("Armour", 11, 47.1f, 180); Put("Bust", 16, 47.1f, 180); Put("Bust", 31.5f, 47.1f, 180); Put("Armour", 37, 47.1f, 180); Put("Armour", 39.1f, 29, 270); Put("Bust", 39.1f, 44, 270);
            foreach (float x in new[] { 11f, 24f, 37f }) Put("Bust", x, 75.1f, 180);
            Put("Vitrine", 24, 61, 0); Put("Armour", 39.1f, 62, 270);
            foreach (float x in new[] { 52f, 64f, 76f }) Put(x == 64 ? "Armour" : "Bust", x, 75.1f, 180);
            Put("Plant", 58, 75.2f, 0); Put("Plant", 70, 75.2f, 50);
            // Natural history
            Put("Beast", 124.4f, 57, 90); Put("Plant", 98, 78.8f, 20); Put("Plant", 126.8f, 78.8f, 70); Put("Vitrine", 112, 73, 90); Put("Bust", 126.9f, 66, 270); Put("Telescope", 98.4f, 46, 200);
            // At the foot of the back stair
            Put("Armour", 105, 35.1f, 180); Put("Bust", 101, 35.1f, 180); Put("Plant", 119, 35, 0); Put("Vitrine", 101, 24, 90); Put("Vitrine", 117.5f, 30, 90);
            // Upper floor: landing, long gallery, reading room
            Put("Bust", 94, 39.1f, 180, true); Put("Plant", 114.6f, 39, 0, true); Put("Vitrine", 97, 24, 90, true); Put("Armour", 115, 34, 270, true);
            foreach (float x in new[] { 50f, 66f, 98f, 108f }) Put(x == 98 ? "Armour" : "Bust", x, 59.1f, 180, true);
            Put("Vitrine", 104, 52, 90, true); Put("Vitrine", 60, 48.6f, 0, true);
            Put("Desk", 80, 32.6f, 180, true); Put("Desk", 57, 20, 180, true); Put("Telescope", 82.4f, 20, 60, true);
            // The office before the research room, and the room itself
            Put("Desk", 34, 62.6f, 180, true); Put("Blackboard", 11.6f, 62.8f, 180, true); Put("Bust", 39, 58, 270, true);
            Put("Desk", 14.6f, 10.4f, 60, true); Put("Desk", 28, 8.4f, 120, true); Put("Desk", 29.4f, 18.4f, 250, true); Put("Desk", 14.4f, 19.4f, 140, true); Put("Desk", 12, 26.6f, 180, true);
            Put("Blackboard", 23.4f, 21.4f, 190, true); Put("Blackboard", 34.6f, 15, 270, true); Put("Telescope", 17.6f, 22.2f, 150, true); Put("Telescope", 34, 22, 150, true); Put("Plant", 9.4f, 14.6f, 0, true); Put("Vitrine", 22, 7.4f, 0, true);
            // In the middle of the floors
            Put("Vitrine", 63.6f, 20.6f, 90); Put("Plant", 63.8f, 34.6f, 20);
            Put("Plant", 71.8f, 26, 20); Put("Vitrine", 72.6f, 22.6f, 90); Put("Vitrine", 80.6f, 33.4f, 0);
            Put("Vitrine", 24, 33.6f, 0); Put("Beast", 24, 26.4f, 0); Put("Bust", 10.5f, 38.6f, 225); Put("Bust", 32.6f, 30.6f, 225); Put("Vitrine", 10.4f, 26, 90); Put("Plant", 34, 24, 0);
            Put("Armour", 17.4f, 66, 200); Put("Armour", 30.6f, 66, 200);
            Put("Beast", 102, 49, 20); Put("Vitrine", 118, 46.6f, 90); Put("Vitrine", 104.6f, 66, 90); Put("Vitrine", 112, 30.4f, 0); Put("Armour", 107, 24, 200);
            foreach (float x in new[] { 59f, 74f }) Put("Vitrine", x, 54, 0, true);
            Put("Bust", 82, 50.2f, 200, true); Put("Bust", 47, 54, 270, true); Put("Vitrine", 104, 31, 0, true);
            if (end == "") s.Put("Museum/PR_Museum_Artifact_Quiet", 22, 0.03f, Up + 14, 180);
        }

        /// <summary>The skeletons of the museum that are only that: (x, z, facing).</summary>
        public static readonly (float x, float z, float yaw)[] RealSkeletons =
        {
            (35, 36, 200), (56, 66, 170), (122, 68, 220), (96.5f, Up + 31, 150), (66, Up + 54, 190), (65, Up + 20, 160),
        };

        private const string Crawler = "enemy_lath_crawler", Unclassified = "enemy_elite_unclassified";
        private const float StandTop = 0.16f;

        // Skeletons on stands, the same in both states of the house. In the ruin some of the stands are left to the monsters
        // (zones.json, exhibit_yaw_deg); there only the bone dust under them is put here. The restored ones are all dead.
        private static void Skeletons(SetDresser s, string end)
        {
            bool ruined = end != "";
            var crawler = new Vector3(0.9f, 1.4f, 1.5f);
            void Stand(float x, float z, float yaw)
            {
                s.Put("Museum/PR_Museum_Dais" + end, x, 0.03f, z, yaw, 1, false);
                s.Step(x, z, 1.6f, StandTop);
                s.Lamp(x + 0.4f, 2.8f, z - 1, ruined ? 2700 : 2900, ruined ? 3800 : 1300, 5, 0, false); // the same light on the dead and on the others
            }
            foreach ((float x, float z, float yaw) in RealSkeletons)
            {
                Stand(x, z, yaw);
                s.Mounted(Crawler, x, StandTop, z, yaw, crawler);
            }
            ZoneDef ruin = GameDatabase.LoadFromDirectory(Application.dataPath + "/Data").Zones.Get("z00a_museum_ruin");
            foreach (ZoneFixedPack p in ruin.FixedPacks)
            {
                if (p.ExhibitYawDeg == null) continue;
                Position3 at = ZoneMap.Place(ruin, p.Submap, p.PosM);
                float x = (float)at.X, z = (float)at.Z, yaw = (float)p.ExhibitYawDeg;
                Stand(x, z, yaw);
                if (ruined) s.Put("Museum/PR_Museum_BoneDust", x, StandTop + 0.03f, z, x * 7, 0.7f, false);
                else s.Mounted(Crawler, x, StandTop, z, yaw, crawler);
            }

            // The centrepiece, alone in the room before the research room.
            Position3 b = ZoneMap.Place(ruin, ruin.Bosses[0].Submap, ruin.Bosses[0].PosM);
            float bx = (float)b.X, bz = (float)b.Z;
            s.Put("Museum/PR_Museum_GreatDais" + end, bx, 0.03f, bz, 180, 1, false);
            s.Platform(bx, bz, 8.4f, 3.6f, 0.18f);
            if (!ruined)
            {
                s.Mounted(Unclassified, bx, 0.18f, bz, (float)ruin.Bosses[0].ExhibitYawDeg, new Vector3(1.4f, 1.8f, 5.5f));
                foreach (float x in new[] { -3f, -1f, 1f, 3f }) foreach (float z in new[] { -3f, 3f }) s.Put("Museum/PR_Museum_Rope", bx + x, 0.03f, bz + z, 0);
            }
            else
            {
                s.Put("Museum/PR_Museum_BoneDust", bx + 1.5f, 0.21f, bz, 0, 0.9f, false);
                Gate(s, "gate_in", 42, Up + 52, 90);
                Gate(s, "gate_out", 24, Up + 34, 0);
            }
            void Put(string piece, float x, float z, float yaw) => s.Put("Museum/PR_Museum_" + piece + end, x, 0.03f, Up + z, yaw);
            // Nothing to hide behind: no case stands in this room.
            foreach (float x in new[] { 15f, 29f }) Put("Bust", x, 62.8f, 180);
            Put("Armour", 9.4f, 57, 90); Put("Armour", 9.4f, 43, 90); Put("Bust", 9.4f, 50, 90); Put("Plant", 9.6f, 37.6f, 30); Put("Plant", 38.4f, 37.8f, 80);
            Put("Armour", 39, 46, 270);
            // Light on it alone.
            s.Lamp(bx + 1, 3.6f, bz - 1.5f, ruined ? 2600 : 2900, ruined ? 7000 : 6500, 12, ruined ? 0.08f : 0, true);
        }

        private static void Gate(SetDresser s, string kind, float x, float z, float yaw)
        {
            ArenaPoint gate = s.Arena(kind, x, z);
            GameObject iron = s.Put("Museum/EN_Museum_Gate", x, 0, z, yaw);
            foreach (Transform t in iron.GetComponentsInChildren<Transform>()) t.gameObject.isStatic = false; // it falls
            iron.transform.SetParent(gate.transform, true);
            gate.gameObject.AddComponent<Unity.AI.Navigation.NavMeshModifier>().ignoreFromBuild = true;
            // A shut gate stops the skeleton as well.
            var bar = iron.AddComponent<UnityEngine.AI.NavMeshObstacle>();
            bar.shape = UnityEngine.AI.NavMeshObstacleShape.Box;
            bar.center = new Vector3(0, 1, 0);
            bar.size = new Vector3(8.4f, 4, 0.6f);
            bar.carving = true;
            bar.carveOnlyStationary = false;
            bar.enabled = false; // until it falls
        }

        // Where it comes through the walls: (x, z, faces west instead of south).
        private static void Curtains(SetDresser s)
        {
            int n = 0;
            foreach ((float x, float z, bool west) in new[]
            {
                (58f, 52f, false), (78f, 52f, false), (88f, 48f, true), (88f, 22f, true), (18f, 48f, false), (34f, 48f, false), (40f, 26f, true), (18f, 76f, false), (30f, 76f, false), (40f, 74f, true),
                (58f, 76f, false), (82f, 76f, false), (110f, 80f, false), (122f, 80f, false), (128f, 70f, true), (128f, 50f, true), (98f, 36f, false), (122f, 36f, false), (128f, 30f, true),
                (98f, Up + 40f, false), (116f, Up + 30f, true), (54f, Up + 60f, false), (78f, Up + 60f, false), (94f, Up + 60f, false), (116f, Up + 54f, true), (58f, Up + 36f, false), (84f, Up + 26f, true),
                (18f, Up + 64f, false), (40f, Up + 42f, true), (14f, Up + 28f, false), (30f, Up + 28f, false), (36f, Up + 22f, true), (36f, Up + 10f, true),
            })
                s.Put("Museum/PR_Museum_OozeCurtain_" + (n++ % 2 == 0 ? "A" : "B"), x - (west ? 0.35f : 0), 0, z - (west ? 0 : 0.35f), west ? 270 : 180, 1, false);
            // What runs down the broken stair reaches far into the hall.
            foreach ((float x, float z, float size) in new[] { (66f, 41.6f, 1.7f), (71f, 42.6f, 1.4f), (62.6f, 44f, 1.2f), (68.6f, 39.4f, 1.1f) }) s.Put("Museum/PR_Museum_OozeFlow", x, 0.04f, z, x * 31, size, false);
            foreach ((float x, float z) in new[] { (63.4f, 46f), (72.8f, 45.6f), (125f, 22.6f) }) s.Put("Museum/PR_Museum_Growth", x, 0, z, x * 17, 1.1f, false);
        }

        // People who came to look at things. They stand; nobody here has anything to say about the last ten minutes.
        private static void Visitors(SetDresser s)
        {
            foreach ((string who, float x, float z, float yaw) in new[]
            {
                ("female", 80.4f, 38.2f, 80f), ("male", 80.2f, 40.2f, 105f), ("female", 61.8f, 47.6f, 0f), ("male", 57.6f, 26.4f, 10f), ("female", 13.6f, 32.8f, 20f), ("male", 24.6f, 38.4f, 60f),
                ("male", 29f, 45.2f, 20f), ("female", 25.8f, 68.2f, 200f), ("male", 64.6f, 72.2f, 0f), ("female", 108f, 53.2f, 10f), ("male", 109.4f, 53.4f, 350f), ("female", 121f, 57f, 90f),
                ("male", 103.6f, 24.4f, 270f), ("female", 58.4f, Up + 54.4f, 0f), ("male", 90.6f, Up + 54.6f, 5f), ("female", 79.4f, Up + 30.4f, 0f), ("male", 32.6f, Up + 60.2f, 10f),
            }) s.Arena("visitor:npc_townsfolk_" + who, x, z).transform.rotation = Quaternion.Euler(0, yaw, 0);
        }

        // A knotted carpet (fam_carpets.py). The ruin has the same one, gnawed and in folds. Sizes are multiples of 25 cm.
        private static void Rug(SetDresser s, float x, float z, float w, float d, bool ruined)
        {
            string Size(float v) => v.ToString(System.Globalization.CultureInfo.InvariantCulture).Replace('.', 'p');
            s.Put("Museum/EN_Museum_Carpet_" + Size(w) + "x" + Size(d) + (ruined ? "_Ruin" : ""), x, 0.045f, z, 0, 1, false);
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
            }) s.Lamp(x, 3.2f, z, 2500, 7800, 12.5f, 0, shadow); // pools of light, and dusk between them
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
