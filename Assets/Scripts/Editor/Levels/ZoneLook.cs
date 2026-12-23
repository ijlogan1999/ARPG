using System;
using DrownedStar.Core.World;
using DrownedStar.Game.World;
using UnityEngine;

namespace DrownedStar.Editor.Levels
{
    /// <summary>What a zone is made of and how it is lit (ART_DIRECTION 2). The map itself is zones.json.</summary>
    public sealed partial class ZoneLook
    {
        public GroundLook Ground = new GroundLook();
        public string[] Trees = { "Props/PR_AppleTree_A", "Props/PR_AppleTree_B", "Props/PR_AppleTree_C" };
        public string[] Cover = { "Props/PR_Crate_Stack", "Props/PR_Barrel" };
        public string[] Rocks = { "Terrain/EN_Terrain_Rock_Medium_4m", "Terrain/EN_Terrain_Rock_Small_2m" };
        public Building[] Buildings = new Building[0];
        public Action<SetDresser> SetPieces;
        /// <summary>Dresses one 'o' cell instead of a piece of <see cref="Cover"/>.</summary>
        public Action<SetDresser, ZoneMap, int, int> CoverCell;
        /// <summary>Strews things over a walkable cell.</summary>
        public Action<SetDresser, ZoneMap, int, int, System.Random> FloorCell;
        /// <summary>Where the world loses its colour: middle, radius, and how far the change reaches out.</summary>
        public Vector2 GreyAt;
        /// <summary>Puddles per open cell above and below ground, and drops of rain per second.</summary>
        public float Puddles, PuddlesBelow, Rain;
        public float GreyRadius, GreyBlend = 40;
        public float Exposure = 9, SunLux = 2000, SunKelvin = 4100, SunElevation = 30, SunAzimuth = 255;
        public Color SunFilter = Color.white;
        /// <summary>True for a zone under the ground: the player carries a light everywhere.</summary>
        public bool Cave;
        public Color SkyTop, SkyMiddle, SkyBottom, FogColor;
        public float SkyExposure = 9, FogDistance = 70, FogHeight = 12;
        /// <summary>Ground of the submaps below the first, or null when there are none.</summary>
        public GroundLook Below;
        /// <summary>Below ground: stops less sky, and the share of the sun or moon that is left.</summary>
        public float BelowDarker = 1, BelowSun = 0.5f;

        /// <summary>The look of a zone, or null when it is not designed yet.</summary>
        public static ZoneLook For(string zoneId)
        {
            switch (zoneId)
            {
                case "z00a_museum_ruin": return Museum(true);
                case "z00m_museum": return Museum(false);
                case "z01_rail_cut": return RailCut();
                case "z01b_tide_marsh": return TideMarsh();
                case "z00_marrow_harbor": return MarrowHarbor();
                case "z02_saltworks": return Saltworks();
                case "z02b_lighthouse": return Lighthouse();
                case "z03_hollow_fields": return HollowFields();
                case "z04_st_brine": return Church();
                case "z05_cistern": return Cistern();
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
            Puddles = 0.12f,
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

        // Wet dusk over a cannery that keeps running by itself. Brighter than the recipe for the same reason as the town.
        private static ZoneLook Saltworks() => new ZoneLook
        {
            Puddles = 0.17f,
            Ground = new GroundLook { Ground = "M_mud", Patch = "M_gravel_ballast", Road = "M_cobble_wet", Cliff = "M_rock_wet", CliffHeight = 4, RoadSymbols = ":<>WH" },
            Cover = new[] { "Props/PR_Crate_Stack", "Props/PR_Barrel_Salt" },
            Trees = new[] { "Rail/EN_Rail_TelegraphPole" },
            Exposure = 3.5f, SunLux = 20, SunKelvin = 5200, SunFilter = Hex("A9BDC4"), SunElevation = 36, SunAzimuth = 215,
            SkyTop = new Color(0.12f, 0.17f, 0.21f), SkyMiddle = new Color(0.20f, 0.26f, 0.26f), SkyBottom = new Color(0.06f, 0.08f, 0.08f), SkyExposure = 6.3f,
            FogDistance = 75, FogHeight = 7, FogColor = Hex("8FA39C"),
            Buildings = new[]
            {
                new Building // fish houses and the cannery floor
                {
                    Walls = Building.Cells(19, 5, 42, 10), Body = "M_clapboard_weathered", Floor = "Town/EN_Harbor_Floor_Wood_Rotten_4x4",
                    Rooms = new[] { Building.Cells(23, 6, 28, 10), Building.Cells(33, 6, 38, 9), Building.Cells(19, 8, 39, 8) },
                    Outside = new[] { "Town/EN_Harbor_Wall_Clapboard_Window2", "Town/EN_Harbor_Wall_Clapboard_Damaged", "Town/EN_Harbor_Wall_Clapboard_Plain" },
                    Inside = new[] { "Town/EN_Harbor_Wall_Clapboard_Plain", "Town/EN_Harbor_Wall_Clapboard_Window" },
                },
                new Building // stores along the north side
                {
                    Walls = Building.Cells(19, 1, 45, 4), Body = "M_brick_red", Rooms = new[] { Building.Cells(20, 4, 30, 4) },
                    Outside = new[] { "Town/EN_Harbor_Wall_Brick_Window2", "Town/EN_Harbor_Wall_Brick_LoadingDoor", "Town/EN_Harbor_Wall_Brick_Damaged" },
                },
                new Building // net loft
                {
                    Walls = Building.Cells(10, 11, 32, 15), Body = "M_clapboard_weathered", Floor = "Town/EN_Harbor_Floor_Wood_4x4",
                    Rooms = new[] { Building.Cells(17, 11, 30, 14), Building.Cells(14, 13, 16, 13), Building.Cells(21, 15, 21, 15) },
                    Outside = new[] { "Town/EN_Harbor_Wall_Clapboard_Window", "Town/EN_Harbor_Wall_Clapboard_Plain" },
                    Inside = new[] { "Town/EN_Harbor_Wall_Clapboard_Plain", "Town/EN_Harbor_Wall_Clapboard_Window2" },
                },
                new Building // salt store between the loft and the flats
                {
                    Walls = Building.Cells(34, 11, 45, 15), Body = "M_brick_red",
                    Outside = new[] { "Town/EN_Harbor_Wall_Brick_Plain", "Town/EN_Harbor_Wall_Brick_Damaged" },
                },
                new Building // sheds on both sides of the office walk
                {
                    Walls = Building.Cells(46, 11, 54, 11), Body = "M_clapboard_painted_green",
                    Outside = new[] { "Town/EN_Harbor_Wall_ClapboardGreen_Window", "Town/EN_Harbor_Wall_ClapboardGreen_Plain" },
                },
                new Building { Walls = Building.Cells(54, 2, 59, 6), Body = "M_brick_red", Outside = new[] { "Town/EN_Harbor_Wall_Brick_Window2", "Town/EN_Harbor_Wall_Brick_Plain" } },
                new Building { Walls = Building.Cells(10, 5, 13, 6), Body = "M_brick_red", Outside = new[] { "Town/EN_Harbor_Wall_Brick_Plain" } },
            },
            SetPieces = s =>
            {
                // Few lamps still burn on the way down; the haven is the bright one.
                foreach ((float x, float z) in new[] { (22f, 98f), (46f, 98f), (38f, 74f), (30f, 34f), (226f, 58f), (226f, 38f), (222f, 82f) })
                {
                    s.Put("Props/PR_GasLampPost", x, 0, z, x * 3);
                    s.Lamp(x, 3.4f, z, 2000, 5600, 15, 0.08f, x == 22);
                }
                // The office of the harbourmaster: a floor, three low walls, and what they left behind.
                for (float x = 174; x <= 226; x += 4) for (float z = 66; z <= 82; z += 4) s.Put("Dock/EN_Harbor_Pier_Deck_4x4", x, 0.02f, z, 0, 1, false);
                s.Box("M_clapboard_painted_green", 195, 81, 9, 3, 0.4f);
                s.Box("M_clapboard_painted_green", 207, 81, 7, 3, 0.4f);
                s.Box("M_clapboard_painted_green", 210.6f, 78.6f, 0.4f, 3, 5);
                s.Counter(195, 78.4f, 4);
                s.Shelf(207, 80.3f, 5);
                s.Table(189, 72, 15);
                s.Lamp(203, 2.6f, 77, 2200, 5200, 14);
                // The pier out to the causeway.
                for (float z = 6; z <= 58; z += 4)
                    for (float x = 222; x <= 234; x += 4)
                        if (z >= 14 || x >= 230) s.Put(((int)(x + z) / 4) % 7 == 0 ? "Dock/EN_Harbor_Pier_Deck_Broken_4x4" : "Dock/EN_Harbor_Pier_Deck_4x4", x, 0.02f, z, 0, 1, false);
                for (float z = 16; z <= 40; z += 8) { s.Put("Props/PR_Bollard", 220.6f, 0, z); s.Put("Props/PR_Bollard", 235.6f, 0, z); }
                // The cannery line runs by itself, lit from inside by something that is not a lamp.
                s.Box("M_brass_tarnished", 146, 82.2f, 20, 0.9f, 1.4f);
                s.Box("M_wood_dark", 146, 82.2f, 20.4f, 0.12f, 1.7f, 0, 0.94f, false);
                for (float x = 138; x <= 154; x += 4) s.Put("Props/PR_FishBox", x, 1.06f, 82.2f, x * 11, 0.9f, false);
                s.Hue(146, 2.2f, 80, 5200, 14);
                s.Hue(138, 1.6f, 71, 2600, 10);
                s.Lamp(104, 2.4f, 78, 1900, 4200, 13, 0.25f);
                s.Table(98, 80, 0); s.Table(108, 71, 90);
                s.Put("Props/PR_Barrel_Salt", 114, 0.03f, 81.6f); s.Put("Props/PR_Barrel_Salt", 115.2f, 0.03f, 80.6f);
                // Net loft.
                foreach ((float x, float z) in new[] { (78f, 60f), (112f, 54f) }) s.Lamp(x, 2.4f, z, 2000, 4400, 14, 0.1f);
                foreach (float x in new[] { 84f, 92f, 100f }) s.Put("Dock/EN_Harbor_NetRack_4m", x, 0.03f, 62.6f, 180);
                foreach (float x in new[] { 76f, 90f, 106f }) s.Put("Props/PR_NetPile", x, 0.03f, 51, x * 9, 1.2f, false);
                s.Put("Props/PR_RopeCoil", 116, 0.03f, 57);
                // Nell's corner of the flooded lane: a cradle and a light that is hers.
                s.Box("M_wood_dark", 23, 52.4f, 1.1f, 0.5f, 0.6f, 20);
                s.Box("M_linen_cotton", 23, 52.4f, 0.9f, 0.08f, 0.45f, 20, 0.5f, false);
                s.Put("Props/PR_Lantern_Kerosene", 21.6f, 0, 52);
                s.Lamp(21.6f, 1, 51.6f, 1900, 3600, 11, 0.12f);
                // Coffin and Sons, cold-house: the back walls stand, salt bins, and Whitcombe's table.
                s.Box("M_brick_red", 251, 62.6f, 30, 3.6f, 0.6f);
                s.Box("M_brick_red", 266.4f, 50, 0.6f, 3.6f, 25);
                s.Shelf(248, 61.8f, 8);
                foreach (float x in new[] { 240f, 243f, 258f }) s.Box("M_wood_dark", x, 60, 2.4f, 1.1f, 1.8f);
                foreach (float x in new[] { 240f, 243f, 258f }) s.Box("M_linen_cotton", x, 60, 2.1f, 0.1f, 1.5f, 0, 1.1f, false);
                s.Box("M_stone_granite", 257.6f, 49.6f, 2.4f, 0.9f, 1.1f, 10);
                s.Box("M_linen_cotton", 257.6f, 49.6f, 2.2f, 0.03f, 1.2f, 10, 0.94f, false);
                s.Put("Props/PR_Barrel_Salt", 263.6f, 0, 58.4f); s.Put("Props/PR_Barrel_Salt", 264.6f, 0, 57);
                s.Put("Props/PR_Crate_Stack", 239, 0, 45, 12);
                s.Lamp(256, 2.6f, 51, 3000, 5600, 15, 0.03f, true);
                s.Hue(262, 1.2f, 40, 1500, 9);
                // Yards, flats and boats.
                foreach ((float x, float z) in new[] { (134f, 98f), (192f, 95f), (212f, 88f) }) s.Lamp(x, 2.8f, z, 1900, 4600, 14, 0.1f);
                foreach ((float x, float z, float yaw) in new[] { (70f, 26f, 40f), (120f, 18f, 80f), (168f, 40f, 15f), (184f, 24f, 120f), (252f, 14f, 60f) }) s.Put("Props/PR_Rowboat", x, -0.25f, z, yaw, 1.2f, false);
                foreach ((float x, float z) in new[] { (50f, 82f), (128f, 58f), (172f, 54f), (240f, 34f) })
                {
                    s.Put("Props/PR_LobsterPot", x, 0, z, x * 7);
                    s.Put("Props/PR_FishBox", x + 1.6f, 0, z + 0.6f, x * 5);
                    s.Put("Props/PR_NetPile", x + 3, 0, z, x, 1, false);
                }
                s.Hue(176, -0.6f, 34, 2400, 22);
                string[] fish = { "PR_FishBox", "PR_Barrel_Salt", "PR_Crate_1m", "PR_LobsterPot", "PR_NetPile" }, dock = { "PR_Crate_1m", "PR_Crate_Small", "PR_Barrel", "PR_RopeCoil", "PR_LobsterPot" };
                s.Clutter(94, 68, 114, 80, 6, fish);
                s.Clutter(134, 69, 154, 78, 6, fish);
                s.Clutter(72, 50, 120, 61, 9, "PR_RopeCoil", "PR_NetPile", "PR_LobsterPot", "PR_Crate_Small");
                s.Clutter(176, 66, 196, 76, 4, dock);
                s.Clutter(208, 66, 224, 80, 4, dock);
                s.Clutter(172, 87, 206, 102, 8, dock);
                s.Clutter(238, 40, 262, 57, 5, "PR_Barrel_Salt", "PR_FishBox", "PR_Crate_1m");
                s.Clutter(223, 12, 233, 56, 7, dock);
                s.Clutter(20, 88, 48, 104, 5, dock);
            },
        };

        // A storm at sea and a lamp that shines in the wrong colour.
        private static ZoneLook Lighthouse() => new ZoneLook
        {
            Puddles = 0.17f, Rain = 700,
            Ground = new GroundLook { Ground = "M_rock_wet", Patch = "M_grass_grey", Road = "M_gravel_ballast", Cliff = "M_rock_wet", CliffHeight = 2, RoadSymbols = "<W^v" },
            Cover = new[] { "Props/PR_Barrel" },
            Exposure = 3.3f, SunLux = 15, SunKelvin = 6500, SunFilter = Hex("A8B6C8"), SunElevation = 48, SunAzimuth = 210,
            SkyTop = new Color(0.10f, 0.13f, 0.18f), SkyMiddle = new Color(0.15f, 0.19f, 0.23f), SkyBottom = new Color(0.04f, 0.05f, 0.06f), SkyExposure = 6,
            FogDistance = 80, FogHeight = 14, FogColor = Hex("6A7684"),
            Buildings = new[]
            {
                new Building // the lamp gallery
                {
                    Walls = Building.Cells(22, 2, 35, 8), Rooms = new[] { Building.Cells(24, 3, 34, 7) }, Body = "M_brass_tarnished", Floor = "Town/EN_Harbor_Floor_Wood_4x4",
                    Outside = new[] { "Town/EN_Harbor_Wall_Plaster_Plain" }, Inside = new[] { "Town/EN_Harbor_Wall_Plaster_Plain" },
                },
                new Building // foot of the tower
                {
                    Walls = Building.Cells(24, 9, 34, 12), Rooms = new[] { Building.Cells(25, 9, 33, 11) }, Body = "M_stone_granite",
                    Outside = new[] { "Town/EN_Harbor_Wall_Plaster_Plain" }, Inside = new[] { "Town/EN_Harbor_Wall_Plaster_Plain" },
                },
                new Building // the keeper's cottage
                {
                    Walls = Building.Cells(22, 14, 28, 16), Rooms = new[] { Building.Cells(23, 15, 27, 15) }, Body = "M_clapboard_weathered",
                    Outside = new[] { "Town/EN_Harbor_Wall_Clapboard_Window", "Town/EN_Harbor_Wall_Clapboard_Plain" },
                    Inside = new[] { "Town/EN_Harbor_Wall_Clapboard_Plain" },
                },
            },
            SetPieces = s =>
            {
                // Landing and the drowned road.
                foreach ((float x, float z) in new[] { (40f, 6f), (66f, 18f), (98f, 36.5f), (134f, 34f) })
                {
                    s.Put("Props/PR_GasLampPost", x, 0, z, x * 5);
                    s.Lamp(x, 3.4f, z, 2000, 5200, 15, 0.12f);
                }
                s.Put("Props/PR_Rowboat", 28, -0.2f, 3, 80, 1.2f, false);
                s.Put("Props/PR_Rowboat", 92, -0.2f, 8, 30, 1.2f, false);
                // Cottage: a dying hearth.
                s.Box("M_brick_red", 95, 27.2f, 2.4f, 1.6f, 0.7f);
                s.Lamp(95, 0.9f, 26.2f, 1700, 3800, 11, 0.25f);
                s.Table(106, 26.8f, 0);
                // Foot of the tower.
                s.Lamp(108, 2.6f, 44, 2100, 5000, 14, 0.1f);
                s.Lamp(128, 2.6f, 44, 2100, 5000, 14, 0.1f);
                s.Shelf(107, 47.4f, 4);
                s.Put("Props/PR_Barrel", 131, 0.03f, 41.6f); s.Put("Props/PR_RopeCoil", 104.6f, 0.03f, 41.4f);
                s.Put("Town/EN_Harbor_Stair_Interior_4m", 118, 0, 52.4f, 0, 1, false);
                // Gallery: the great lens, and the light in it that no oil makes.
                s.Box("M_brass_tarnished", 118, 69.5f, 2.6f, 0.8f, 2.6f, 45);
                s.Box("M_linen_cotton", 118, 69.5f, 1.5f, 2.4f, 1.5f, 0, 0.8f, false);
                s.Hue(118, 3.4f, 69.5f, 16000, 24);
                s.Clutter(104, 41, 132, 48, 5, "PR_Barrel", "PR_RopeCoil", "PR_Crate_Small", "PR_Crate_1m");
                s.Clutter(112, 28, 150, 36, 5, "PR_LobsterPot", "PR_NetPile", "PR_Barrel");
                s.Arena("centre", 118, 69.5f);
                s.Lamp(100, 2.4f, 62, 2100, 2600, 11, 0.1f);
                s.Lamp(136, 2.4f, 62, 2100, 2600, 11, 0.1f);
                foreach ((float x, float z) in new[] { (140f, 21f), (143f, 23f) }) s.Put("Props/PR_Crate_Stack", x + 4, 0, z - 5, x, 0.8f);
            },
        };

        // A fenced plot: rails along its outer edge, pumpkins and bales inside. Low, so it hides nobody.
        private static void Plot(SetDresser s, ZoneMap map, int c, int r)
        {
            var p = map.Center(c, r);
            float x = (float)p.X, z = (float)p.Z;
            foreach ((int dc, int dr, float yaw) in new[] { (0, -1, 0f), (0, 1, 0f), (-1, 0, 90f), (1, 0, 90f) })
                if (map[c + dc, r + dr] != 'o')
                    s.Put((c * 7 + r * 3 + dc) % 6 == 0 ? "Fence/EN_Farm_Fence_Rail_Broken_4m" : "Fence/EN_Farm_Fence_Rail_4m", x + dc * 1.9f, 0, z - dr * 1.9f, yaw, 1, false);
            int kind = (c * 5 + r * 11) % 4;
            if (kind == 3) { s.Put("Props/PR_HayBale", x - 0.4f, 0, z, c * 40, 1.6f, false); s.Put("Props/PR_HayBale", x + 0.8f, 0, z + 0.7f, c * 70, 1.6f, false); }
            else
            {
                s.Put("Props/PR_Pumpkin_Patch", x - 0.6f, 0, z - 0.6f, c * 50, 1.2f, false);
                s.Put("Props/PR_Pumpkin_Patch", x + 0.7f, 0, z + 0.7f, r * 70, 1.1f, false);
            }
        }

        // Bright, wrong daylight over a farm whose orchard has learned to glow.
        private static ZoneLook HollowFields() => new ZoneLook
        {
            Ground = new GroundLook { Ground = "M_grass_grey", Patch = "M_mud", Road = "M_gravel_ballast", Cliff = "M_rock_wet", CliffHeight = 5, RoadSymbols = ":<>W" },
            Exposure = 7.2f, SunLux = 1900, SunKelvin = 6200, SunFilter = Hex("DDE6C8"), SunElevation = 52, SunAzimuth = 215,
            SkyTop = new Color(0.40f, 0.45f, 0.46f), SkyMiddle = new Color(0.52f, 0.55f, 0.50f), SkyBottom = new Color(0.16f, 0.17f, 0.14f), SkyExposure = 9.3f,
            FogDistance = 95, FogHeight = 10, FogColor = Hex("B9C2AE"),
            GreyAt = new Vector2(262, 46), GreyRadius = 14, GreyBlend = 42,
            CoverCell = (s, map, c, r) =>
            {
                var p = map.Center(c, r);
                if ((c != 62 && c != 66) || (r != 16 && r != 18)) { Plot(s, map, c, r); return; }
                var drums = s.Arena("drum", (float)p.X, (float)p.Z);
                foreach ((float dx, float dz) in new[] { (-0.45f, -0.3f), (0.5f, -0.2f), (0.05f, 0.55f) })
                    s.Put("Props/PR_Drum_Kerosene", (float)p.X + dx, 0, (float)p.Z + dz, dx * 300, 1.35f, false).transform.SetParent(drums.transform, true);
            },
            Buildings = new[]
            {
                new Building // the barn, now the Merrimack camp
                {
                    Walls = Building.Cells(15, 8, 26, 13), Rooms = new[] { Building.Cells(16, 9, 25, 12), Building.Cells(21, 8, 21, 8), Building.Cells(21, 13, 21, 13), Building.Cells(26, 11, 26, 11) }, Body = "M_brick_red",
                    Outside = new[] { "Town/EN_Harbor_Wall_Clapboard_Plain", "Town/EN_Harbor_Wall_Clapboard_Damaged" }, Inside = new[] { "Town/EN_Harbor_Wall_Clapboard_Plain" },
                },
                new Building // the Thessaly farmhouse
                {
                    Walls = Building.Cells(45, 8, 56, 13), Rooms = new[] { Building.Cells(46, 9, 55, 12), Building.Cells(51, 8, 51, 8), Building.Cells(51, 13, 51, 13), Building.Cells(45, 11, 45, 11) }, Body = "M_clapboard_weathered",
                    Outside = new[] { "Town/EN_Harbor_Wall_Clapboard_Window", "Town/EN_Harbor_Wall_Clapboard_Window2", "Town/EN_Harbor_Wall_Clapboard_Plain" },
                    Inside = new[] { "Town/EN_Harbor_Wall_Plaster_Plain", "Town/EN_Harbor_Wall_Clapboard_Window" },
                },
            },
            SetPieces = s =>
            {
                // Scarecrows along the lane that never move. Some of the others do.
                foreach ((float x, float z, float yaw) in new[] { (20f, 98f, 150f), (32f, 97f, 200f), (18f, 90f, 120f), (34f, 89f, 220f), (118f, 92f, 180f), (150f, 62f, 170f), (170f, 90f, 200f) })
                    s.Put("Props/PR_Scarecrow_Frame", x, 0, z, yaw);
                foreach ((float x, float z) in new[] { (30f, 78f), (120f, 40f), (54f, 26f), (150f, 34f), (190f, 30f) }) s.PutTall("Props/PR_Haystack", x, 0, z, x * 7, true);
                // The barn: stalls, straw, the camp's tables and warm lamps.
                foreach ((float x, float z) in new[] { (70f, 77f), (82f, 78f), (98f, 77f), (72f, 65f), (98f, 65f) }) s.Lamp(x, 2.7f, z, 2100, 15000, 13, 0.05f);
                foreach (float x in new[] { 68f, 74f }) s.Box("M_wood_dark", x, 78.5f, 0.2f, 1.2f, 4);
                foreach ((float x, float z, float yaw) in new[] { (67f, 79f, 0f), (71f, 78.6f, 30f), (100f, 79f, 0f), (101.4f, 77.8f, 80f), (66f, 64.5f, 10f) }) s.Put("Props/PR_HayBale", x, 0.03f, z, yaw, 1.7f);
                s.Table(92, 76, 10); s.Table(94, 66, 80); s.Table(74, 66, 0);
                s.Shelf(90, 79.4f, 5);
                s.Put("Props/PR_Crate_Stack", 102, 0.03f, 65, 15, 0.9f); s.Put("Props/PR_Barrel", 66, 0.03f, 71);
                // The farmhouse: kitchen, parlour and the nursery with its cradle.
                foreach ((float x, float z) in new[] { (192f, 76f), (210f, 77f), (220f, 66f) }) s.Lamp(x, 2.5f, z, 2000, 9000, 12, 0.15f);
                s.Table(190, 67, 0); s.Table(200, 77, 90);
                s.Shelf(188, 79.4f, 5); s.Counter(192, 78.6f, 4);
                s.Box("M_wool_coat", 200, 70, 7, 0.02f, 5, 0, 0.05f, false);
                s.Box("M_wood_dark", 213, 77.4f, 1.2f, 0.5f, 0.7f, 15); s.Box("M_linen_cotton", 213, 77.4f, 1, 0.08f, 0.55f, 15, 0.5f, false);
                s.Box("M_wood_dark", 220, 77.6f, 2.2f, 0.5f, 3.2f); s.Box("M_linen_cotton", 220, 77.6f, 2, 0.15f, 3, 0, 0.5f, false);
                // The survey tent at the end of the field road.
                foreach (int side in new[] { -1, 1 })
                {
                    GameObject cloth = s.Box("M_linen_cotton", 142 + side * 1.25f, 19, 3.1f, 0.06f, 5, 0, 1.15f, false);
                    cloth.transform.rotation = Quaternion.Euler(0, 0, side * -50);
                }
                s.Put("Props/PR_Crate_1m", 134.6f, 0, 16.4f, 20); s.Put("Props/PR_Crate_Small", 135.8f, 0, 17.2f, 50); s.Put("Props/PR_Lantern_Kerosene", 140, 0, 15);
                s.Lamp(140, 1.2f, 15.2f, 1900, 9000, 10, 0.1f);
                s.Clutter(108, 86, 126, 100, 4, "PR_HayBale", "PR_Barrel", "PR_Pumpkin");
                s.Clutter(60, 88, 108, 94, 5, "PR_HayBale", "PR_Barrel", "PR_Crate_1m");
                s.Clutter(160, 88, 200, 100, 5, "PR_HayBale", "PR_Barrel", "PR_Pumpkin");
                s.Clutter(28, 24, 76, 44, 7, "PR_HayBale", "PR_Pumpkin_Patch", "PR_Pumpkin");
                s.Clutter(140, 20, 200, 44, 8, "PR_HayBale", "PR_Pumpkin_Patch", "PR_Crate_1m");
                // The orchard is lit from below.
                foreach ((float x, float z) in new[] { (240f, 78f), (268f, 72f), (246f, 62f), (278f, 60f), (244f, 30f), (278f, 30f) }) s.Hue(x, 0.8f, z, 26000, 15);
                foreach ((float x, float z) in new[] { (236f, 82f), (284f, 74f), (284f, 26f), (240f, 24f) }) s.Put("Props/PR_AppleTree_HueOvergrown", x, 0, z, x * 5, 1.2f);
                // The well.
                for (int i = 0; i < 10; i++)
                {
                    float a = i * Mathf.PI / 5;
                    s.Box("M_stone_granite", 262 + Mathf.Cos(a) * 1.7f, 46 + Mathf.Sin(a) * 1.7f, 1.05f, 0.45f, 0.4f, 90 - i * 36, 0, false);
                }
                s.Box("M_hue_emissive", 262, 46, 2.3f, 0.02f, 2.3f, 45, 0.02f, false);
                s.Hue(262, 1.4f, 46, 60000, 22);
                s.Arena("centre", 262, 46);
            },
        };

        // A church in a storm, split down the middle, and the crypt the sea found under it.
        private static ZoneLook Church() => new ZoneLook
        {
            Puddles = 0.05f, PuddlesBelow = 0.15f,
            Ground = new GroundLook { Ground = "M_grass_grey", Patch = "M_mud", Road = "M_cobble_wet", Cliff = "M_rock_wet", CliffHeight = 3, RoadSymbols = ":<>Wv" },
            Below = new GroundLook { Ground = "M_flagstone", Patch = "M_rock_wet", Road = "M_cobble_wet", Cliff = "M_rock_wet", CliffHeight = 3, RoadSymbols = ":<>W^", Water = "M_water_cistern" },
            Exposure = 3.4f, SunLux = 20, SunKelvin = 6500, SunFilter = Hex("A6B4CC"), SunElevation = 46, SunAzimuth = 210,
            SkyTop = new Color(0.10f, 0.13f, 0.19f), SkyMiddle = new Color(0.16f, 0.20f, 0.25f), SkyBottom = new Color(0.05f, 0.06f, 0.07f), SkyExposure = 6.1f,
            FogDistance = 85, FogHeight = 10, FogColor = Hex("6E7888"),
            CoverCell = (s, map, c, r) =>
            {
                var p = map.Center(c, r);
                float x = (float)p.X, z = (float)p.Z;
                bool nave = c < 37 && r > 8;
                string[] from = nave ? new[] { "Church/EN_Church_Pew_4m", "Church/EN_Church_Pew_4m", "Church/EN_Church_Pew_Broken_4m", "Church/EN_Church_Pew_4m", "Church/EN_Church_Pew_Overturned_4m" }
                    : new[] { "Props/PR_Gravestone_Obelisk", "Props/PR_Gravestone_Ledger", "Props/PR_Gravestone_Cross", "Props/PR_Gravestone_Ledger" };
                string piece = from[(c * 3 + r * 5) % from.Length];
                if (nave) foreach (float dx in new[] { -1f, 0.8f }) s.Put(piece, x + dx, 0.03f, z, 90, 0.95f, false);
                else s.Put(piece, x, 0, z, (c * 37 + r * 11) % 24 - 12, 1.3f, false);
            },
            Buildings = new[]
            {
                new Building // the nave with the Lady Chapel and the vestry
                {
                    Walls = Building.Cells(15, 8, 45, 17), Body = "M_stone_granite", Floor = "Church/EN_Church_Floor_Nave_4x4", OpenWater = true, Height = 5.6f,
                    Rooms = new[]
                    {
                        Building.Cells(21, 9, 36, 12), Building.Cells(19, 13, 36, 16), Building.Cells(16, 9, 19, 11), Building.Cells(38, 9, 44, 15), Building.Cells(24, 8, 24, 8), Building.Cells(36, 8, 36, 8),
                        Building.Cells(20, 10, 20, 10), Building.Cells(37, 10, 37, 10), Building.Cells(18, 12, 18, 12), Building.Cells(41, 12, 41, 12), Building.Cells(22, 17, 22, 17), Building.Cells(34, 17, 34, 17),
                    },
                    Outside = new[] { "Church/EN_Church_Wall_Granite_Lancet", "Church/EN_Church_Wall_Granite_Buttress", "Church/EN_Church_Wall_Granite_Plain" },
                    Inside = new[] { "Church/EN_Church_Wall_Granite_Lancet", "Church/EN_Church_Wall_Granite_Plain", "Church/EN_Church_Wall_Granite_LancetHue", "Church/EN_Church_Wall_Granite_Plain" },
                },
                new Building // the undercroft: every wall of it
                {
                    Submap = 1, Walls = Building.Cells(0, 0, 65, 16), Body = "M_stone_granite", Cap = "M_rock_wet", Height = 3.6f,
                    Outside = new[] { "Church/EN_Church_Crypt_NicheWall_4m" },
                },
            },
            SetPieces = s =>
            {
                // The bluff road and the churchyard.
                foreach ((float x, float z) in new[] { (42f, 83f), (74f, 75f), (106f, 83f), (110f, 68f), (62f, 42f), (74f, 22f) })
                {
                    s.Put("Props/PR_GasLampPost", x, 0, z, x * 3);
                    s.Lamp(x, 3.4f, z, 2000, 5200, 15, 0.1f);
                }
                string[] graves = { "PR_Gravestone_Rounded", "PR_Gravestone_Cross", "PR_Gravestone_Leaning", "PR_Gravestone_Obelisk", "PR_Gravestone_Ledger" };
                s.Clutter(34, 64, 66, 72, 6, graves);
                s.Clutter(72, 64, 90, 86, 5, graves);
                s.Clutter(116, 64, 136, 86, 6, graves);
                s.Clutter(148, 62, 192, 84, 8, graves);
                s.Clutter(186, 38, 202, 60, 5, graves);
                s.Clutter(208, 6, 236, 22, 5, graves);
                s.PutTall("Church/EN_Church_BellTower", 128, 0, 95, 0);
                s.Lamp(172, 2.6f, 76, 2000, 4200, 13, 0.2f);
                s.Lamp(192, 2.6f, 50, 2000, 4200, 13, 0.2f);
                // The nave: candles that nobody lit, columns, the altar, and what shines up through the crack.
                foreach ((float x, float z, float yaw) in new[] { (86f, 58.4f, 180f), (100f, 58.4f, 180f), (128f, 58.4f, 180f), (142f, 58.4f, 180f), (78f, 42f, 90f), (92f, 31.4f, 0f), (134f, 31.4f, 0f) })
                {
                    s.Put("Props/PR_VotiveRack_Haven", x, 0.03f, z, yaw);
                    s.Lamp(x, 1.9f, z < 32 ? z + 0.6f : z - 0.6f, 1900, 9000, 15, 0.15f);
                }
                foreach (float x in new[] { 90f, 106f, 122f, 138f }) s.PutTall("Church/EN_Church_Column_8m", x, 0, 58.6f, 0, true);
                s.Put("Church/EN_Church_OrganPipes", 114, 0.03f, 58.6f, 180);
                s.Put("Church/EN_Church_Altar", 145.8f, 0.03f, 42, 270);
                s.Put("Church/EN_Church_Pulpit", 142, 0.03f, 34, 250);
                s.Box("M_leather_worn", 138, 42, 11, 0.02f, 3, 0, 0.05f, false);
                s.Lamp(144, 2.6f, 42, 1900, 7000, 14, 0.12f, true);
                foreach ((float x, float z) in new[] { (114f, 54f), (112f, 44f), (110f, 32f) }) s.Hue(x, 0.6f, z, 7000, 14);
                // Lady Chapel.
                s.Put("Church/EN_Church_Altar", 66, 0.03f, 58, 180, 0.7f);
                s.Put("Church/EN_Church_Pew_4m", 74, 0.03f, 57.6f, 0, 0.8f);
                // Vestry.
                s.Lamp(164, 2.6f, 54, 2100, 5200, 14, 0.05f);
                s.Lamp(172, 2.6f, 38, 2100, 5200, 14, 0.05f);
                s.Shelf(158, 59.2f, 6); s.Shelf(172, 59.2f, 5);
                s.Table(172, 50, 80); s.Counter(158, 42, 4);
                s.Box("M_leather_worn", 164, 50, 8, 0.02f, 5, 0, 0.05f, false);
                s.Clutter(154, 34, 160, 40, 2, "PR_Crate_1m", "PR_Crate_Small");
                // South cloister and the tide-door.
                foreach ((float x, float z) in new[] { (92f, 18f), (130f, 22f), (160f, 18f), (190f, 24f) }) s.Lamp(x, 2.8f, z, 1900, 4600, 14, 0.12f);
                s.Clutter(78, 6, 104, 24, 4, "PR_Gravestone_Rounded", "PR_Barrel", "PR_Crate_1m");
                s.Clutter(140, 8, 184, 26, 7, "PR_Gravestone_Rounded", "PR_Gravestone_Cross", "PR_Barrel_Salt");
                s.PutTall("Church/EN_Church_Arch_Gothic_4m", 218, 0, 17.4f, 180);
                s.Lamp(222, 2.4f, 16, 2000, 5200, 13, 0.08f);

                // The undercroft: oil lamps far apart.
                const float U = 400;
                foreach ((float x, float z) in new[] { (54f, 58f), (46f, 46f), (74f, 47f), (102f, 47f), (92f, 55f), (134f, 55f), (158f, 55f), (54f, 36f), (110f, 39f), (64f, 10f), (134f, 6f), (166f, 30f), (174f, 10f), (88f, 30f), (140f, 24f), (112f, 14f) })
                {
                    s.Put("Props/PR_Lantern_Kerosene", x + 1.2f, 0, U + z, x * 9);
                    s.Lamp(x + 1, 1.7f, U + z, 1900, 7500, 15, 0.15f);
                }
                foreach (float x in new[] { 74f, 102f, 130f, 158f })
                    foreach (float z in new[] { 32f, 12f }) s.PutTall("Church/EN_Church_Crypt_Pillar", x, -0.2f, U + z, 0, true);
                foreach ((float x, float z, float yaw) in new[] { (78f, 44f, 90f), (106f, 49f, 0f), (126f, 57f, 0f), (140f, 51f, 20f), (90f, 6f, 5f), (110f, 5f, 0f), (150f, 5f, 0f), (54f, 50f, 90f) }) s.Put("Props/PR_Gravestone_Ledger", x, 0, U + z, yaw, 1.1f);
                s.Hue(92, 0.4f, U + 18, 5200, 20);
                s.Hue(166, 0.9f, U + 14, 2600, 9);
                // The old chapel: braziers, salt, and four niches with someone kneeling in each.
                s.Arena("centre", 218, U + 44);
                s.Brazier(201, U + 38); s.Brazier(218, U + 32); s.Brazier(238, U + 42);
                foreach ((float x, float z) in new[] { (198.4f, 54f), (198.4f, 45.5f), (212f, 29.6f), (237f, 29.6f), (250f, 40f), (222f, 59f) })
                {
                    ArenaPoint barrel = s.Arena("salt", x, U + z);
                    s.Put("Props/PR_Barrel_Salt", x, 0, U + z, x * 11, 1.25f, false).transform.SetParent(barrel.transform, true);
                }
                foreach ((float x, float z) in new[] { (212f, 58f), (232f, 58f), (204f, 30f), (228f, 30f) }) s.Arena("add:niche", x, U + z);
                foreach ((float x, float z) in new[] { (206f, 54f), (226f, 32f), (234f, 46f) }) s.Arena("add:enemy_gill_gutter", x, U + z);
                foreach ((float x, float z) in new[] { (208f, 58f), (240f, 58f), (246f, 34f) })
                    s.Lamp(x, 2.2f, U + z, 1900, 4200, 13, 0.1f).transform.SetParent(s.Arena("lamp", x, U + z).transform, true);
                s.Put("Church/EN_Church_Altar", 250.6f, 0, U + 46, 270);
                s.Hue(218, 0.5f, U + 44, 5200, 18);
                s.Hue(250, 1.2f, U + 30, 4200, 10);
                s.Put("Church/EN_Church_Pew_Broken_4m", 208, 0, U + 55, 10); s.Put("Church/EN_Church_Pew_4m", 228, 0, U + 54.6f, 0);
            },
        };

        // Wet coral-ribbed rock under the church. What little light there is comes from the fragment, and grows towards it.
        private static ZoneLook Cistern() => new ZoneLook
        {
            Puddles = 0.13f,
            Ground = new GroundLook { Ground = "M_rock_wet", Patch = "M_mud", Road = "M_cobble_wet", Cliff = "M_rock_wet", CliffHeight = 7, RoadSymbols = ":<>W+", Water = "M_water_cistern" },
            Rocks = new[] { "Cave/EN_Cistern_Stalagmite_Cluster", "Terrain/EN_Terrain_Rock_Small_2m" },
            Cave = true,
            Exposure = 3.3f, SunLux = 34, SunKelvin = 8000, SunFilter = Hex("9A96D8"), SunElevation = 55, SunAzimuth = 215,
            SkyTop = new Color(0.12f, 0.10f, 0.20f), SkyMiddle = new Color(0.15f, 0.13f, 0.24f), SkyBottom = new Color(0.06f, 0.05f, 0.10f), SkyExposure = 6.4f,
            FogDistance = 60, FogHeight = 9, FogColor = Hex("5A5676"),
            CoverCell = (s, map, c, r) => s.PutTall("Cave/EN_Cistern_Pillar_Rock_10m", (float)map.Center(c, r).X, -0.2f, (float)map.Center(c, r).Z, c * 40, true),
            SetPieces = s =>
            {
                // The stair and the smugglers' tunnel.
                s.Put("Cave/EN_Cistern_Stair_Rough_4m", 26, 0, 86, 180, 1, false);
                foreach ((float x, float z, float yaw) in new[] { (46f, 78f, 90f), (62f, 74f, 90f), (30f, 34f, 0f) }) s.PutTall("Cave/EN_Cistern_SmugglersTunnel_Frame_4m", x, 0, z, yaw);
                foreach ((float x, float z) in new[] { (32f, 79f), (52f, 77f), (36f, 57f), (26f, 30f) })
                {
                    s.Put("Props/PR_Lantern_Kerosene", x, 0, z, x * 9);
                    s.Lamp(x, 1.7f, z, 1900, 6500, 13, 0.15f);
                }
                s.Clutter(18, 42, 30, 50, 2, "PR_Crate_1m", "PR_Barrel");
                s.Clutter(22, 22, 40, 28, 2, "PR_Crate_1m", "PR_Barrel_Salt", "PR_Crate_Small");
                // Kneeling Hearers hold candles.
                foreach ((float x, float z) in new[] { (94f, 74f), (118f, 66f) })
                {
                    s.Put("Props/PR_VotiveRack_Haven", x + 2.6f, 0, z + 2.2f, 200);
                    s.Lamp(x, 1.5f, z, 1900, 7000, 13, 0.15f);
                }
                foreach ((float x, float z) in new[] { (84f, 55f), (124f, 50f), (146f, 38f), (60f, 26f), (112f, 12f), (156f, 12f), (206f, 10f) })
                    s.PutTall("Cave/EN_Cistern_Pillar_Rock_10m", x, -0.4f, z, x * 3, true);
                // The phonograph on its ledge.
                s.Box("M_wood_dark", 71, 21, 0.9f, 0.75f, 0.7f, 20);
                s.Box("M_leather_worn", 71, 21, 0.5f, 0.28f, 0.42f, 20, 0.78f, false);
                s.Box("M_brass_tarnished", 71.1f, 21.1f, 0.12f, 0.5f, 0.12f, 20, 1.02f, false);
                s.Box("M_brass_tarnished", 71.1f, 20.95f, 0.5f, 0.42f, 0.34f, 20, 1.45f, false);
                s.Lamp(70, 1.7f, 22, 2000, 4600, 11, 0.1f);
                // The light of the fragment seeps through the rock, stronger the closer one comes.
                foreach ((float x, float z, float lumen) in new[] { (76f, 62f, 1200f), (100f, 46f, 1900f), (128f, 58f, 2600f), (92f, 24f, 1800f), (124f, 22f, 2800f), (150f, 46f, 3600f), (160f, 24f, 4200f), (184f, 14f, 5200f), (198f, 22f, 6500f) })
                    s.Hue(x, 3, z, lumen * 6, 24);

                // The Tide-Bishop's cavern.
                s.Arena("centre", 198, 50);
                GameObject dais = s.Put("Cave/EN_Cistern_Arena_Dais", 198, 0, 50, 0, 1, false);
                dais.transform.localScale = new Vector3(0.8f, DaisHeight / 1.2f, 0.8f);
                s.Step(198, 50, 5, DaisHeight);
                s.Brazier(222, 50); // east, then west
                s.Brazier(178.5f, 50);
                foreach (float angle in new[] { 20f, 65f, 110f, 160f, 205f, 250f, 295f, 335f })
                {
                    // Drowned pews in a ring, with ways through.
                    Vector3 at = Quaternion.Euler(0, angle, 0) * Vector3.forward * 13.5f;
                    s.Put("Church/" + (angle % 2 == 0 ? "EN_Church_Pew_4m" : "EN_Church_Pew_Broken_4m"), 200 + at.x, -0.25f, 51 + at.z, angle, 0.9f);
                }
                foreach ((float x, float z) in new[] { (186f, 69f), (214f, 69f) }) s.Arena("add:ledge", x, z);
                foreach ((float x, float z) in new[] { (190f, 35f), (200f, 34f), (210f, 35f) }) s.Arena("add:enemy_tidebound_dockhand", x, z);
                foreach ((float x, float z) in new[] { (213f, 46f), (216f, 51f), (213f, 56f), (184f, 45f), (182f, 55f), (187f, 60f) }) s.Arena("add:enemy_hearer", x, z);
                foreach ((float x, float z) in new[] { (184f, 40f), (218f, 60f) }) s.Arena("add:enemy_gill_gutter", x, z);
                // The fragment over the north end, chained to the rock.
                ArenaPoint star = s.Arena("fragment", 200, 72);
                s.PutTall("Props/PR_StarFragment", 200, 3.2f, 75, 30).transform.SetParent(star.transform, true);
                foreach ((float x, float y, float z, float lumen, float range) in new[] { (200f, 9f, 67f, 190000f, 55f), (186f, 5f, 54f, 46000f, 28f), (214f, 5f, 46f, 46000f, 28f) })
                    s.Hue(x, y, z, lumen, range).transform.SetParent(star.transform, true);
                // The water of the fight, the sea that comes back afterwards, the door, and the lamps that show the way out.
                s.Water("water", 202, 52, 57, 45);
                s.Water("flood", 198, 50, 1, 1);
                ArenaPoint door = s.Arena("door", 198, 30);
                s.Put("Church/EN_Church_Wall_Granite_Door", 198, 0, 30, 180, 1, true).transform.SetParent(door.transform, true);
                door.gameObject.AddComponent<Unity.AI.Navigation.NavMeshModifier>().ignoreFromBuild = true; // open until the fight
                foreach ((float x, float z) in new[] { (198f, 26f), (186f, 20f), (170f, 24f), (154f, 28f), (138f, 32f), (122f, 40f), (106f, 48f), (90f, 56f), (76f, 64f), (64f, 72f), (48f, 74f) })
                {
                    Transform lamp = s.Arena("escape", x, z).transform;
                    s.Put("Props/PR_Lantern_Kerosene", x, 0, z, x * 7, 1.4f, false).transform.SetParent(lamp, true);
                    s.Lamp(x, 1.8f, z, 2000, 9000, 14, 0.1f).transform.SetParent(lamp, true);
                }
            },
        };

        /// <summary>Height of the pulpit stone: low enough to walk onto.</summary>
        public const float DaisHeight = 0.28f;

        // The last red light of dusk over a stalled train. The recipe (EV 9, sun at 4 degrees) leaves the whole cutting in
        // black shadow, so the sun stands higher and the exposure is opened up here.
        private static ZoneLook RailCut() => new ZoneLook
        {
            Puddles = 0.06f,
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
