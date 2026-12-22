using System;
using System.Linq;
using DrownedStar.Core.Audio;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Save;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public sealed class AudioRulesTests
    {
        private static SoundsFile Sounds => TestData.Db.SoundsData;

        [Fact]
        public void SlidersPauseAndBreakdownSetTheGroups()
        {
            var mix = new AudioMix(Sounds.Mix);
            var s = new AudioSettings { Master = 1, Music = 0.5, Sfx = 0.8, Ambience = 1, Voice = 1 };
            Assert.Equal(0.5, mix.GroupGain("music", s), 6);
            Assert.Equal(0.8, mix.GroupGain("tells", s), 6);
            mix.Paused = true;
            Assert.Equal(0.8, mix.GroupGain("ui", s), 6);
            Assert.True(mix.GroupGain("music", s) < 0.2);
            mix.Paused = false;
            mix.Breakdown = true;
            Assert.Equal(0.8, mix.GroupGain("sanity", s), 6);
            Assert.True(mix.GroupGain("ambience", s) < 0.3);
        }

        [Fact]
        public void AWarningPushesTheMusicDownAndItComesBack()
        {
            var mix = new AudioMix(Sounds.Mix);
            var s = new AudioSettings { Master = 1, Music = 1, Sfx = 1, Ambience = 1, Voice = 1 };
            mix.Heard("tells", 0.3);
            for (int i = 0; i < 12; i++) mix.Tick(1 / 60.0);
            Assert.Equal(Loudness.Gain(Sounds.Mix.Duck.First(d => d.By == "tells" && d.Group == "music").AmountDb), mix.GroupGain("music", s), 3);
            Assert.Equal(1, mix.GroupGain("tells", s), 6);
            for (int i = 0; i < 60; i++) mix.Tick(1 / 60.0);
            Assert.Equal(1, mix.GroupGain("music", s), 6);
        }

        [Fact]
        public void TheLessSanityTheLouderTheWhispers()
        {
            double last = double.MinValue, bpm = 0;
            for (int sanity = 100; sanity >= 0; sanity--)
            {
                SanityMixRow r = SanityHearing.At(Sounds.Sanity, sanity);
                Assert.True(r.WhispersDb >= last && r.HeartBpm >= bpm, "at " + sanity);
                Assert.Equal(sanity < 75, r.BurstEveryS != null);
                last = r.WhispersDb;
                bpm = r.HeartBpm;
            }
            Assert.Equal(0, Loudness.Gain(SanityHearing.At(Sounds.Sanity, 90).WhispersDb));
        }

        [Fact]
        public void TheMusicRisesFastAndCalmsSlowly()
        {
            var m = new ThreatMeter(Sounds.Music);
            Assert.False(m.InCombat);
            for (int i = 0; i < 60; i++) m.Tick(m.Weight(MonsterRarity.Normal) * 4, 1 / 60.0);
            double few = m.Intensity;
            Assert.True(m.InCombat && few >= Sounds.Music.LayerAt[0] && few < Sounds.Music.LayerAt[1], few.ToString());
            m.Hurt(0.6);
            for (int i = 0; i < 60; i++) m.Tick(m.Weight(MonsterRarity.Boss) + 8, 1 / 60.0);
            Assert.True(m.Intensity >= Sounds.Music.LayerAt[2], m.Intensity.ToString());
            for (int i = 0; i < 120; i++) m.Tick(0, 1 / 60.0);
            Assert.True(m.InCombat && m.Intensity > 0.3);
            for (int i = 0; i < 60 * 10; i++) m.Tick(0, 1 / 60.0);
            Assert.False(m.InCombat);
            Assert.Equal(0, m.Intensity);
        }

        [Fact]
        public void EveryMonsterAttackAndRiteHasASound()
        {
            GameDatabase db = TestData.Db;
            foreach (EnemyDef e in db.EnemiesData.Enemies)
                foreach (EnemyAttackDef a in e.Attacks)
                    Assert.Contains(Sounds.Enemies.SelectMany(x => x.Attacks), x => x.Attack == a.Id && (x.Windup != null || x.Impact != null));
            foreach (RiteDef r in db.RitesData.Rites) Assert.Contains(Sounds.Rites, x => x.Rite == r.Id);
            foreach (ZoneDef z in db.ZonesData.Zones) Assert.Contains(Sounds.Zones, x => x.Zone == z.Id);
        }
    }
}
