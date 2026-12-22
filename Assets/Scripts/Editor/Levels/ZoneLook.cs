using System;
using UnityEngine;

namespace DrownedStar.Editor.Levels
{
    /// <summary>What a zone is made of and how it is lit (ART_DIRECTION 2). The map itself is zones.json.</summary>
    public sealed class ZoneLook
    {
        public GroundLook Ground = new GroundLook();
        public string[] Trees = { "Props/PR_AppleTree_A", "Props/PR_AppleTree_B", "Props/PR_AppleTree_C" };
        public string[] Cover = { "Props/PR_Crate_Stack", "Props/PR_Barrel" };
        public string[] Rocks = { "Terrain/EN_Terrain_Rock_Medium_4m", "Terrain/EN_Terrain_Rock_Small_2m" };
        public Building[] Buildings = new Building[0];
        public Action<SetDresser> SetPieces;
        public float Exposure = 9, SunLux = 2000, SunKelvin = 4100, SunElevation = 30, SunAzimuth = 255;
        public Color SunFilter = Color.white;
        public Color SkyTop, SkyMiddle, SkyBottom, FogColor;
        public float SkyExposure = 9, FogDistance = 70, FogHeight = 12;

        /// <summary>The look of a zone, or null when it is not designed yet.</summary>
        public static ZoneLook For(string zoneId)
        {
            switch (zoneId)
            {
                case "z01_rail_cut": return RailCut();
                case "z00_marrow_harbor": return MarrowHarbor();
                default: return null;
            }
        }

        private static Color Hex(string hex)
        {
            ColorUtility.TryParseHtmlString("#" + hex, out Color c);
            return c;
        }

        // Early night in a wet harbour town that keeps every lamp lit. The moon is brighter than in the recipe (0.6 lux) and the lamps
        // stronger, because the recipe's values left the town black.
        private static ZoneLook MarrowHarbor() => new ZoneLook
        {
            Ground = new GroundLook { Ground = "M_mud", Patch = "M_grass_grey", Road = "M_cobble_wet", Cliff = "M_rock_wet", CliffHeight = 2, RoadSymbols = ":<>W+" },
            Cover = new[] { "Props/PR_Crate_Stack", "Props/PR_Barrel_Salt" },
            Exposure = 3.5f, SunLux = 22, SunKelvin = 4100, SunFilter = Hex("9DB4D6"), SunElevation = 42, SunAzimuth = 205,
            SkyTop = new Color(0.10f, 0.16f, 0.24f), SkyMiddle = new Color(0.16f, 0.24f, 0.28f), SkyBottom = new Color(0.05f, 0.07f, 0.08f), SkyExposure = 6.2f,
            FogDistance = 110, FogHeight = 9, FogColor = Hex("6F8686"),
            Buildings = new[]
            {
                new Building // railway station, and the wall of its yard
                {
                    Walls = Building.Cells(6, 4, 12, 10), Rooms = new[] { Building.Cells(7, 5, 11, 8) }, Body = "M_brick_red",
                    Outside = new[] { "Town/EN_Harbor_Wall_Brick_Window2", "Town/EN_Harbor_Wall_Brick_Plain" },
                },
                new Building { Walls = Building.Cells(6, 11, 6, 13), Body = "M_brick_red" },
                new Building // the Lamplight Hotel
                {
                    Walls = Building.Cells(8, 11, 23, 16), Rooms = new[] { Building.Cells(9, 12, 22, 15), Building.Cells(13, 16, 13, 16) }, Body = "M_clapboard_weathered",
                    Outside = new[] { "Town/EN_Harbor_Wall_Clapboard_Window", "Town/EN_Harbor_Wall_Clapboard_Window2" },
                    Inside = new[] { "Town/EN_Harbor_Wall_Plaster_Plain", "Town/EN_Harbor_Wall_Clapboard_Window" },
                },
                new Building // Pell's Chandlery and its back room
                {
                    Walls = Building.Cells(25, 9, 39, 15), Body = "M_clapboard_painted_green",
                    Rooms = new[] { Building.Cells(26, 12, 38, 12), Building.Cells(34, 10, 38, 11), Building.Cells(26, 13, 29, 14), Building.Cells(36, 13, 38, 14), Building.Cells(28, 15, 28, 15), Building.Cells(37, 15, 37, 15), Building.Cells(30, 11, 30, 11) },
                    Outside = new[] { "Town/EN_Harbor_Wall_ClapboardGreen_Shopfront", "Town/EN_Harbor_Wall_ClapboardGreen_Window" },
                },
                new Building // Front Street shops
                {
                    Walls = Building.Cells(32, 3, 38, 5), Body = "M_brick_red",
                    Outside = new[] { "Town/EN_Harbor_Wall_Clapboard_Shopfront", "Town/EN_Harbor_Wall_Brick_Window2", "Town/EN_Harbor_Wall_ClapboardGreen_Shopfront" },
                },
            },
            SetPieces = s =>
            {
                // Gas lamps along Front Street, the square, the alley and the quay.
                foreach (float x in new[] { 58f, 78f, 98f, 126f, 146f, 166f })
                {
                    s.Put("Props/PR_GasLampPost", x, 0, 71.4f, 180);
                    s.Lamp(x, 3.4f, 71.2f, 2000, 6300, 15, 0.04f, x == 98 || x == 126);
                }
                foreach (float x in new[] { 66f, 118f, 156f, 184f })
                {
                    s.Put("Props/PR_GasLampPost", x, 0, 60.6f, 0);
                    s.Lamp(x, 3.4f, 60.8f, 2000, 6300, 15, 0.04f);
                }
                foreach (float x in new[] { 58f, 82f, 106f, 130f, 154f })
                {
                    s.Put("Props/PR_GasLampPost", x, 0, 25f, 0);
                    s.Lamp(x, 3.4f, 25.2f, 1900, 5600, 15, 0.06f);
                }
                s.Lamp(94, 3, 84, 2000, 4900, 14, 0.05f);
                s.Lamp(178, 3, 18, 1900, 4900, 14, 0.08f);
                s.Lamp(98, 2.6f, 44, 2000, 2800, 11, 0.05f);
                // Houses on the hill behind the town.
                int n = 0;
                foreach ((float x, float z, string house) in new[]
                {
                    (32f, 88f, "House_2Storey"), (48f, 90f, "House_1Storey"), (62f, 88f, "Shop_2Storey"), (116f, 95f, "House_1Storey"), (136f, 97f, "House_2Storey"),
                    (154f, 91f, "House_1Storey"), (168f, 89f, "House_2Storey"), (184f, 91f, "House_1Storey"),
                })
                {
                    s.PutTall("Town/EN_Harbor_Building_" + house, x, 0.6f, z, 180 + (n % 3 - 1) * 6);
                    s.Lamp(x, 2.4f, z - 6.2f, 2300, 3500, 12);
                    n++;
                }
                // The train that goes nowhere, on the station siding.
                foreach (float z in new[] { 74f, 58f })
                {
                    GameObject carriage = s.PutTall("Rail/EN_Rail_PassengerCarriage", 14, -0.1f, z);
                    carriage.transform.localScale = new Vector3(1, 1, 0.58f);
                }
                for (float z = 50; z <= 82; z += 4) s.Put("Rail/EN_Rail_Track_Straight_4m", 14, -0.12f, z, 0, 1, false);
                s.Lamp(23, 2.8f, 70, 2100, 4900, 14, 0.03f);
                s.Counter(44, 74.6f, 5);
                s.Put("Church/EN_Church_Pew_4m", 37, 0.03f, 63.6f, 0, 0.8f);
                s.Put("Church/EN_Church_Pew_4m", 43, 0.03f, 63.6f, 0, 0.8f);
                s.Lamp(38, 2.6f, 68, 2200, 4200, 13);
                // The Lamplight Hotel: the warmest, steadiest light of the act.
                foreach ((float x, float z) in new[] { (42f, 46f), (58f, 44f), (70f, 36f), (86f, 38f), (46f, 34f) }) s.Lamp(x, 2.7f, z, 2200, 4550, 13);
                s.Lamp(54, 2.4f, 27f, 2200, 4900, 13);
                s.Counter(42, 44.2f, 5);
                s.Shelf(42, 47.4f, 5);
                s.Box("M_wool_coat", 52, 38, 5, 0.02f, 9, 0, 0.05f, false);
                s.Box("M_burlap", 76, 42.4f, 8, 0.02f, 6, 0, 0.05f, false);
                foreach ((float x, float z, float yaw) in new[] { (60f, 41f, 0f), (67f, 44f, 90f), (66f, 35.5f, 0f), (82.5f, 43.5f, 15f), (84f, 35.5f, 90f) }) s.Table(x, z, yaw);
                s.Box("M_wood_floor", 81, 47.3f, 3, 1.9f, 0.6f);
                s.Shelf(66, 47.5f, 0.1f + 3);
                s.Box("M_stone_granite", 74, 47.6f, 3.2f, 1.5f, 0.7f);
                foreach (float x in new[] { 55f, 87f }) s.Put("Church/EN_Church_Pew_4m", x, 0.03f, 47.1f, 180, 0.8f);
                s.Put("Props/PR_Barrel", 37.2f, 0, 46.8f);
                s.Put("Props/PR_Brazier", 74, 0.03f, 46.8f);
                s.Lamp(74, 1.3f, 46.6f, 1700, 2450, 10, 0.2f);
                s.Put("Town/EN_Harbor_Stair_Interior_4m", 89.6f, 0, 34, 0);
                // Pell's shop.
                foreach ((float x, float z) in new[] { (146f, 48f), (112f, 44f), (128f, 46f), (150f, 38f) }) s.Lamp(x, 2.6f, z, 2400, 3850, 12);
                s.Counter(150, 48.2f, 5);
                s.Shelf(147, 55.5f, 6);
                s.Shelf(155.6f, 49, 5, 90);
                s.Counter(144, 45, 3, 90);
                s.Shelf(118, 47.5f, 6);
                s.Table(110, 38.5f, 20);
                s.Box("M_burlap", 147, 46, 7, 0.02f, 4, 0, 0.05f, false);
                s.Put("Props/PR_Crate_Stack", 137.4f, 0.03f, 54.2f, 5, 0.8f);
                s.Put("Props/PR_Barrel_Salt", 154.6f, 0.03f, 54.6f);
                s.Put("Props/PR_Barrel", 153.6f, 0.03f, 54.8f);
                s.Put("Props/PR_RopeCoil", 106, 0.03f, 38);
                s.Put("Props/PR_Crate_1m", 105.4f, 0.03f, 45.8f, 12);
                s.Put("Dock/EN_Harbor_NetRack_4m", 111, 0.03f, 47.2f, 180);
                // Parked for good.
                s.Put("Props/PR_ModelT", 140, 0, 74.4f, 82);
                s.Put("Props/PR_FireHydrant", 121, 0, 72.4f);
                // The quay.
                for (float x = 54; x <= 174; x += 4) s.Put("Dock/EN_Harbor_Pier_Deck_4x4", x, 0.03f, 26, 0, 1, false);
                for (float x = 54; x <= 158; x += 8) s.Put("Props/PR_Bollard", x, 0, 24.4f);
                foreach ((float x, float z, float yaw) in new[] { (64f, 14f, 70f), (92f, 12.5f, 95f), (128f, 14f, 80f), (150f, 11f, 110f) }) s.Put("Props/PR_Rowboat", x, -0.25f, z, yaw, 1.2f, false);
                foreach ((float x, float z) in new[] { (76f, 28.6f), (112f, 23.4f), (142f, 28.4f) })
                {
                    s.Put("Props/PR_LobsterPot", x, 0.03f, z, x * 7);
                    s.Put("Props/PR_NetPile", x + 2, 0.03f, z, x * 3, 1, false);
                    s.Put("Props/PR_FishBox", x + 3.6f, 0.03f, z, x * 5);
                }
                // Something under the harbour glows back.
                s.Hue(108, 0.6f, 8, 900, 18);
            },
        };

        // The last red light of dusk over a stalled train. The recipe (EV 9, sun at 4 degrees) leaves the whole cutting in
        // black shadow, so the sun stands higher and the exposure is opened up here.
        private static ZoneLook RailCut() => new ZoneLook
        {
            Exposure = 7.1f, SunLux = 2200, SunKelvin = 3000, SunElevation = 24, SunAzimuth = 255,
            SkyTop = new Color(0.20f, 0.24f, 0.36f), SkyMiddle = new Color(0.42f, 0.34f, 0.36f), SkyBottom = new Color(0.10f, 0.09f, 0.11f), SkyExposure = 9f,
            FogDistance = 70, FogHeight = 12, FogColor = Hex("8E8494"),
            SetPieces = s =>
            {
                // The train: three carriages on the north line, two and spilled freight on the south line.
                foreach (float x in new[] { 34f, 54f, 74f })
                {
                    s.PutTall("Rail/EN_Rail_PassengerCarriage", x, -0.12f, 54, 90);
                    s.Lamp(x - 6, 2.6f, 51.8f, 2400, 9000, 9, 0.35f);
                }
                foreach (float x in new[] { 34f, 54f }) s.PutTall("Rail/EN_Rail_PassengerCarriage", x, -0.12f, 42, 90);
                for (float x = 26; x <= 82; x += 4)
                {
                    s.Put("Rail/EN_Rail_Track_Straight_4m", x, -0.12f, 54, 90, 1, false);
                    if (x < 76) s.Put("Rail/EN_Rail_Track_Straight_4m", x, -0.12f, 42, 90, 1, false);
                }
                s.Put("Props/PR_Crate_Stack", 67, 0, 42, 12, 1.2f, false);
                s.Put("Props/PR_Crate_Stack", 70.5f, 0, 41.4f, 80, 1.2f, false);
                s.Put("Props/PR_Crate_1m", 73.5f, 0, 42.6f, 30, 1.2f, false);
                // The wreck across the line that splits the way.
                GameObject wreck = s.PutTall("Rail/EN_Rail_PassengerCarriage", 164, 1.1f, 48, 68);
                wreck.transform.rotation = Quaternion.Euler(0, 68, 0) * Quaternion.Euler(4, 0, 74);
                s.Put("Props/PR_Crate_Stack", 154.5f, 0, 45.5f, 40, 1, false);
                s.Put("Props/PR_Crate_1m", 173.5f, 0, 50, 15, 1.2f, false);
                s.Lamp(160, 1.4f, 43.2f, 1700, 14000, 11, 0.25f, true);
                // Signal box, where Hollis Marsh waits.
                s.PutTall("Town/EN_Harbor_Building_House_1Storey", 174, 0, 39.5f, 0, true);
                s.Put("Props/PR_Lantern_Kerosene", 168.6f, 0, 44.6f);
                s.Lamp(168.6f, 1.2f, 45, 1900, 9000, 10, 0.1f, true);
                // Lanterns dropped by passengers.
                foreach ((float x, float z) in new[] { (22f, 57.5f), (90f, 50f), (128f, 46f), (212f, 50f) })
                {
                    s.Put("Props/PR_Lantern_Kerosene", x, 0, z, x * 13);
                    s.Lamp(x, 0.9f, z, 1900, 6000, 9, 0.1f);
                }
                for (float x = 100; x <= 236; x += 34) s.Put("Rail/EN_Rail_TelegraphPole", x, 0, 53.4f, 90);
                // The gibbet on the ridge, with something humming in it.
                s.Put("Rail/EN_Rail_TelegraphPole", 146, -2, 73.5f, 20);
                s.Hue(146, 3.2f, 72.5f, 5000, 9);
                // Level crossing.
                s.Put("Props/PR_HitchingPost", 243, 0, 40, 90);
                s.Put("Props/PR_GasLampPost", 249, 0, 41, 200);
                s.Lamp(249, 3.4f, 41, 2000, 9000, 11, 0.04f, true);
            },
        };
    }
}
