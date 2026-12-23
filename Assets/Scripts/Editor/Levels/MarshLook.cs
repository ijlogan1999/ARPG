using DrownedStar.Core.Entities;
using DrownedStar.Core.World;
using UnityEngine;

namespace DrownedStar.Editor.Levels
{
    public sealed partial class ZoneLook
    {
        // How far the mud lies under the boards, and where the water stands when the tide is out.
        private const float MudDepth = 0.22f, LowWater = -0.32f, BoardTop = 0.03f;
        private const string MarshDry = ":<>WHQ";

        // Night on the flats. The town road is under the mud with its lamps still standing; a boardwalk with lanterns leads across.
        private static ZoneLook TideMarsh() => new ZoneLook
        {
            Ground = new GroundLook
            {
                Ground = "M_mud", Patch = "M_grass_grey", Road = "M_mud", Cliff = "M_rock_wet", RoadSymbols = "", CliffHeight = 3.5f,
                Sunk = MudDepth, WaterLevel = LowWater, Tide = true,
            },
            Exposure = 3.1f, SunLux = 30, SunKelvin = 4100, SunFilter = Hex("9DB4D6"), SunElevation = 42, SunAzimuth = 165,
            SkyTop = new Color(0.09f, 0.14f, 0.22f), SkyMiddle = new Color(0.17f, 0.24f, 0.29f), SkyBottom = new Color(0.05f, 0.07f, 0.08f), SkyExposure = 6.2f,
            FogDistance = 75, FogHeight = 8, FogColor = Hex("738A8C"),
            Buildings = new[]
            {
                new Building // the ferryman's hut, open to the south
                {
                    Walls = Building.Cells(38, 9, 41, 10), Rooms = new[] { Building.Cells(39, 10, 40, 10) }, Body = "M_clapboard_weathered", Height = 3,
                    Outside = new[] { "Town/EN_Harbor_Wall_Clapboard_Plain" },
                },
            },
            CoverCell = (s, map, c, r) =>
            {
                Position3 p = map.Center(c, r);
                s.Put((c + r) % 2 == 0 ? "Props/PR_Crate_Stack" : "Props/PR_Rowboat", (float)p.X, -MudDepth, (float)p.Z, c * 37, 1.25f, false);
            },
            FloorCell = (s, map, c, r, rng) =>
            {
                if (MarshDry.IndexOf(map[c, r]) < 0) return;
                Position3 p = map.Center(c, r);
                float x = (float)p.X, z = (float)p.Z;
                s.Platform(x, z, 4, 4, BoardTop, -0.6f);
                bool hut = r == 10 && (c == 39 || c == 40);
                if (!hut) s.Put(rng.Next(9) == 0 ? "Dock/EN_Harbor_Pier_Deck_Broken_4x4" : "Dock/EN_Harbor_Pier_Deck_4x4", x, BoardTop - 0.01f, z, rng.Next(2) * 180, 1, false);
            },
            SetPieces = s =>
            {
                // A lantern on a post at every turn and end of the boards, so the next one is always in sight.
                foreach ((float x, float z) in new[]
                {
                    (6f, 68.2f), (28f, 68.2f), (52.2f, 68.2f), (48f, 43.8f), (70f, 48.2f), (92.2f, 43.8f), (92f, 72.2f), (116f, 72.2f), (144.2f, 72.2f), (139.8f, 54f),
                    (178f, 56.2f), (184.2f, 48f), (180f, 35.8f), (204f, 40.2f), (228.2f, 35.8f), (223.8f, 54f), (223.8f, 68.2f), (248f, 68.2f), (264f, 63.8f), (284f, 68.2f), (302f, 68.2f),
                })
                {
                    s.Box("M_wood_dark", x, z, 0.14f, 1.7f, 0.14f, x * 5, -0.5f, false);
                    s.Put("Props/PR_Lantern_Kerosene", x, 1.2f, z, x * 13, 1, false);
                    s.Lamp(x, 1.7f, z, 1900, 5200, 12, 0.1f);
                }
                // The road that went under: its lamps, still in line, and what was on it that night.
                foreach ((float x, float lean) in new[] { (22f, 6f), (58f, -9f), (110f, 12f), (202f, -5f), (290f, 8f) })
                    s.Put("Props/PR_GasLampPost", x, -1.1f, 58, 180, 1, false).transform.rotation = Quaternion.Euler(lean, 180, lean * 0.6f);
                s.Put("Props/PR_ModelT", 42, -0.75f, 38, 64, 1, false).transform.rotation = Quaternion.Euler(7, 64, -9);
                foreach ((float x, float z, float yaw) in new[] { (12f, 78f, 0f), (86f, 80f, 12f), (150f, 78f, -6f), (210f, 80f, 4f), (274f, 78f, 0f) })
                    s.Put("Fence/EN_Farm_Fence_Rail_Broken_4m", x, -0.3f, z, yaw, 1, false);
                // Boats at the shore and in the creeks.
                foreach ((float x, float z, float yaw) in new[] { (28f, 15f, 70f), (70f, 66f, 8f), (116f, 13f, 100f), (190f, 14f, 60f), (252f, 13f, 95f), (260f, 40f, 4f) })
                    s.Put("Props/PR_Rowboat", x, -0.4f, z, yaw, 1.2f, false);
                s.Put("Dock/EN_Harbor_NetRack_4m", 174, BoardTop, 43.4f, 180, 1, false);

                // The hut: a stove light, a bench, and the shoes of everyone who walked, in pairs, toes to the wall. The chest stands where the front row begins.
                s.Lamp(160, 2.2f, 58, 2000, 5200, 11, 0.08f, true);
                s.Put("Props/PR_Lantern_Kerosene", 164.6f, 0.52f, 59.2f, 20, 1, false);
                s.Box("M_wood_floor", 164.6f, 59.2f, 1.2f, 0.45f, 0.5f);
                s.Put("Props/PR_RopeCoil", 155.6f, BoardTop, 59.2f, 0, 1, false);
                for (int row = 0; row < 2; row++)
                    for (int i = row == 0 ? 0 : 3; i < 9; i++) Shoes(s, 157.4f + i * 0.62f, 59.4f - row * 0.62f, i + row * 9);
                for (int i = 0; i < 11; i++) { Shoes(s, 148.6f + i * 0.62f, 55.4f, i); Shoes(s, 165.4f + i * 0.62f, 55.4f, i + 5); }

                // The first lamps of the town behind the last boards.
                foreach ((float x, float z, string house) in new[] { (318f, 78f, "House_1Storey"), (322f, 56f, "House_2Storey"), (320f, 38f, "House_1Storey") })
                {
                    s.PutTall("Town/EN_Harbor_Building_" + house, x, 0.4f, z, 270);
                    s.Lamp(x - 6, 2.6f, z, 2300, 4600, 14);
                }
            },
        };

        private static void Shoes(SetDresser s, float x, float z, int number)
        {
            string of = number % 3 == 0 ? "M_wood_dark" : "M_leather_worn";
            float size = number % 4 == 3 ? 0.75f : 1; // some are small
            foreach (float side in new[] { -0.075f, 0.075f })
            {
                s.Box(of, x + side * size, z, 0.1f * size, 0.07f * size, 0.28f * size, number % 5 - 2, BoardTop, false);
                s.Box(of, x + side * size, z - 0.09f * size, 0.09f * size, 0.13f * size, 0.1f * size, number % 5 - 2, BoardTop, false);
            }
        }
    }
}
