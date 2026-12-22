using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Save;

namespace DrownedStar.Core.Audio
{
    /// <summary>Decibels and loudness factors.</summary>
    public static class Loudness
    {
        /// <summary>At or below this nothing is heard.</summary>
        public const double SilentDb = -80;

        /// <summary>Decibels as a factor.</summary>
        public static double Gain(double db) => db <= SilentDb ? 0 : Math.Pow(10, db / 20);
    }

    /// <summary>
    /// How loud each sound group is at the moment (sounds.json <c>mix</c>): the player's sliders, the pause, a breakdown, and
    /// the ducking of one group while a more important one is heard.
    /// </summary>
    public sealed class AudioMix
    {
        private const double AttackS = 0.05;
        private readonly SoundsMix _cfg;
        private readonly double[] _duck;
        private readonly Dictionary<string, double> _heard = new Dictionary<string, double>(StringComparer.Ordinal);
        private readonly Dictionary<string, SoundsMixGroup> _groups = new Dictionary<string, SoundsMixGroup>(StringComparer.Ordinal);

        /// <summary>Creates the mix.</summary>
        public AudioMix(SoundsMix cfg)
        {
            _cfg = cfg;
            _duck = new double[cfg.Duck.Count];
            foreach (SoundsMixGroup g in cfg.Groups) _groups[g.Id] = g;
        }

        /// <summary>True while a menu stops the world.</summary>
        public bool Paused { get; set; }
        /// <summary>True during a breakdown.</summary>
        public bool Breakdown { get; set; }

        /// <summary>Something of a group (or <c>loot_unique</c>) is heard for this long.</summary>
        public void Heard(string by, double seconds)
        {
            _heard.TryGetValue(by, out double left);
            _heard[by] = Math.Max(left, seconds);
        }

        /// <summary>Moves the ducking on.</summary>
        public void Tick(double dt)
        {
            for (int i = 0; i < _duck.Length; i++)
            {
                SoundsMixDuck d = _cfg.Duck[i];
                bool on = _heard.TryGetValue(d.By, out double left) && left > 0;
                double step = dt / (on ? AttackS : Math.Max(0.01, d.ReleaseS));
                _duck[i] = on ? Math.Min(1, _duck[i] + step) : Math.Max(0, _duck[i] - step);
            }
            foreach (string by in new List<string>(_heard.Keys)) _heard[by] -= dt;
        }

        /// <summary>The factor for everything in a group; the master volume is not in it.</summary>
        public double GroupGain(string group, AudioSettings settings)
        {
            SoundsMixGroup g = _groups[group];
            double slider = g.Slider == "music" ? settings.Music : g.Slider == "ambience" ? settings.Ambience : g.Slider == "voice" ? settings.Voice : settings.Sfx;
            double db = 0;
            for (int i = 0; i < _duck.Length; i++) if (_cfg.Duck[i].Group == group) db += _cfg.Duck[i].AmountDb * _duck[i];
            if (Paused && group != "ui") db += _cfg.PauseDb;
            if (Breakdown && group != "ui" && group != "sanity" && group != "voice") db += _cfg.BreakdownDb;
            return slider * Loudness.Gain(db);
        }

        /// <summary>True for groups that do not echo with the room.</summary>
        public bool IsDry(string group) => _groups[group].Dry;
    }

    /// <summary>What a troubled mind hears.</summary>
    public static class SanityHearing
    {
        /// <summary>The row for a Sanity value, blended between the two rows around it.</summary>
        public static SanityMixRow At(IReadOnlyList<SanityMixRow> rows, double sanity)
        {
            if (sanity >= rows[0].At) return rows[0];
            for (int i = 1; i < rows.Count; i++)
            {
                SanityMixRow a = rows[i - 1], b = rows[i];
                if (sanity < b.At) continue;
                double k = (a.At - sanity) / (a.At - b.At);
                double Mix(double x, double y) => x + (y - x) * k;
                return new SanityMixRow
                {
                    At = sanity,
                    WhispersDb = Mix(a.WhispersDb, b.WhispersDb),
                    TinnitusDb = Mix(a.TinnitusDb, b.TinnitusDb),
                    HeartDb = Mix(a.HeartDb, b.HeartDb),
                    HeartBpm = Mix(a.HeartBpm, b.HeartBpm),
                    DroneDb = Mix(a.DroneDb, b.DroneDb),
                    BurstDb = Mix(a.BurstDb, b.BurstDb),
                    LowpassHz = Mix(a.LowpassHz, b.LowpassHz),
                    BurstEveryS = a.BurstEveryS == null || b.BurstEveryS == null ? (k >= 1 ? b.BurstEveryS : a.BurstEveryS)
                        : new Range2(Mix(a.BurstEveryS.Min, b.BurstEveryS.Min), Mix(a.BurstEveryS.Max, b.BurstEveryS.Max)),
                };
            }
            return rows[rows.Count - 1];
        }
    }

    /// <summary>
    /// How dangerous the moment is, from 0 to 1 (sounds.json <c>music.threat</c>): the monsters that hunt the player, by
    /// rarity, and the damage taken lately. Rises fast and falls slowly.
    /// </summary>
    public sealed class ThreatMeter
    {
        private readonly SoundsMusicThreat _cfg;
        private readonly double _calmAfterS;
        private double _recent, _calm;

        /// <summary>Creates the meter.</summary>
        public ThreatMeter(SoundsMusic cfg)
        {
            _cfg = cfg.Threat;
            _calmAfterS = cfg.CalmAfterS;
            _calm = _calmAfterS;
        }

        /// <summary>0 to 1.</summary>
        public double Intensity { get; private set; }
        /// <summary>True from the first hunter until some quiet seconds after the last one.</summary>
        public bool InCombat => _calm < _calmAfterS;

        /// <summary>What one hunter counts.</summary>
        public double Weight(MonsterRarity rarity) =>
            rarity == MonsterRarity.Boss ? _cfg.Boss : rarity == MonsterRarity.Rare ? _cfg.Rare : rarity == MonsterRarity.Magic ? _cfg.Magic : _cfg.Normal;

        /// <summary>The player lost this share of their life.</summary>
        public void Hurt(double shareOfLife) => _recent = Math.Min(1, _recent + shareOfLife);

        /// <summary>Moves on; <paramref name="hunters"/> is the sum of the weights of all monsters that hunt the player nearby.</summary>
        public void Tick(double hunters, double dt)
        {
            _recent = Math.Max(0, _recent - dt / _cfg.DamageWindowS);
            _calm = hunters > 0 ? 0 : Math.Min(_calmAfterS, _calm + dt);
            double want = hunters <= 0 ? 0 : _cfg.Share * Math.Min(1, hunters / _cfg.Full) + (1 - _cfg.Share) * _recent;
            double step = dt / (want > Intensity ? _cfg.AttackS : _cfg.ReleaseS);
            Intensity = want > Intensity ? Math.Min(want, Intensity + step) : Math.Max(want, Intensity - step);
        }

        /// <summary>Forgets the fight (a new place, or the player died).</summary>
        public void Reset()
        {
            _recent = Intensity = 0;
            _calm = _calmAfterS;
        }
    }
}
