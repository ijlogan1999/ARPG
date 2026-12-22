using System.Collections.Generic;
using System.Linq;
using DrownedStar.Core.Data;
using UnityEngine;

namespace DrownedStar.Game.Audio
{
    /// <summary>
    /// Chooses the music (sounds.json <c>music</c>). A piece is one or more stems that start together and only change in
    /// loudness; the old piece fades out while the new one fades in.
    /// </summary>
    public sealed class MusicDirector
    {
        private sealed class Piece
        {
            public List<string> Ids;
            public List<SoundPlayer.Voice> Stems;
            public float SilentFor;
        }

        private readonly SoundPlayer _player;
        private readonly SoundsMusic _cfg;
        private readonly List<Piece> _pieces = new List<Piece>();
        private Piece _now;
        private float _exploreLeft = 3, _exploreTime;
        private bool _exploreOn;

        /// <summary>Creates the director.</summary>
        public MusicDirector(SoundPlayer player, SoundsMusic cfg)
        {
            _player = player;
            _cfg = cfg;
        }

        /// <summary>Stems of the piece that is wanted now.</summary>
        public IReadOnlyList<string> Current => _now?.Ids;

        /// <summary>Loudness of a stem, 0 when it is not played.</summary>
        public float LevelOf(string id)
        {
            foreach (Piece p in _pieces) for (int i = 0; i < p.Ids.Count; i++) if (p.Ids[i] == id && p.Stems[i] != null) return p.Stems[i].Level;
            return 0;
        }

        /// <summary>A piece whose stems come in one after the other as the intensity rises.</summary>
        public void Layered(IReadOnlyList<string> stems, double intensity) =>
            Want(stems, i => i >= _cfg.LayerAt.Count || intensity >= _cfg.LayerAt[i] ? 1 : 0);

        /// <summary>A piece of which only some stems are heard; the others wait in time with them (phases of a boss).</summary>
        public void Some(IReadOnlyList<string> stems, ICollection<string> heard) => Want(stems, i => heard.Contains(stems[i]) ? 1 : 0);

        /// <summary>One piece at full loudness (menu, town, safe haven).</summary>
        public void Steady(IReadOnlyList<string> stems) => Want(stems, _ => 1);

        /// <summary>The calm music of an area: it comes and goes, and its second stem joins later.</summary>
        public void Explore(IReadOnlyList<string> stems, float dt)
        {
            _exploreTime += dt;
            if ((_exploreLeft -= dt) <= 0)
            {
                _exploreOn = !_exploreOn;
                _exploreTime = 0;
                Range2 r = _exploreOn ? _cfg.ExploreOnS : _cfg.ExploreOffS;
                _exploreLeft = _player.Random(r.Min, r.Max);
            }
            if (!_exploreOn) { Silence(); return; }
            Want(stems, i => i == 0 || _exploreTime >= _cfg.ExploreSecondAfterS ? 1 : 0);
        }

        /// <summary>No music.</summary>
        public void Silence() => Want(null, null);

        private void Want(IReadOnlyList<string> stems, System.Func<int, float> level)
        {
            if (stems == null) _now = null;
            else if (_now == null || !_now.Ids.SequenceEqual(stems))
            {
                _now = _pieces.Find(p => p.Ids.SequenceEqual(stems)); // it may still be fading out
                if (_now == null)
                {
                    _now = new Piece { Ids = stems.ToList(), Stems = _player.PlayTogether(stems) };
                    _pieces.Add(_now);
                }
            }
            foreach (Piece p in _pieces)
                for (int i = 0; i < p.Stems.Count; i++)
                {
                    if (p.Stems[i] == null) continue;
                    float to = p != _now ? 0 : level(i);
                    p.Stems[i].FadeInto(to, (float)(to > p.Stems[i].Level ? _cfg.FadeInS : _cfg.FadeOutS));
                }
        }

        /// <summary>Ends pieces that nobody hears any more.</summary>
        public void Tick(float dt)
        {
            for (int k = _pieces.Count - 1; k >= 0; k--)
            {
                Piece p = _pieces[k];
                bool heard = p == _now || p.Stems.Any(s => s != null && s.Level > 0);
                p.SilentFor = heard ? 0 : p.SilentFor + dt;
                if (p.SilentFor < 1) continue;
                foreach (SoundPlayer.Voice v in p.Stems) _player.Stop(v);
                _pieces.RemoveAt(k);
            }
        }
    }
}
