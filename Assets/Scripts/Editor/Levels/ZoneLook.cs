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
                default: return null;
            }
        }

        private static Color Hex(string hex)
        {
            ColorUtility.TryParseHtmlString("#" + hex, out Color c);
            return c;
        }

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
