using System;
using DrownedStar.Core.AI;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Session;
using DrownedStar.Game.Player;
using DrownedStar.Game.World;

namespace DrownedStar.Game
{
    /// <summary>The keys, told one at a time during the opening. Each hint stays until the player has done what it says.</summary>
    public sealed class Hints
    {
        private const double Hurt = 0.55;
        private const float RiteHintSeconds = 25;
        private readonly GameSession _s;
        private readonly GameInput _input;
        private float _magic;
        private bool _rolled, _cast;

        /// <summary>Creates the hints of one scene.</summary>
        public Hints(GameSession session, GameInput input)
        {
            _s = session;
            _input = input;
        }

        private string Key(string id) => "[" + _input.KeyName(id) + "]";

        /// <summary>What to show now, or null.</summary>
        public string Next(ZoneRuntime zone, in PlayerCommand command, float dt)
        {
            string at = _s.World.CurrentZone;
            if (at != GameSession.RuinZone && at != GameSession.MuseumZone) return null;
            if (_s.Quests.GetState(GameSession.OpeningQuest) == QuestState.Complete) return null;
            _rolled |= command.Dodge;
            if (!_s.Player.IsAlive) return null;
            if (at == GameSession.MuseumZone)
            {
                _cast |= command.RiteSlot >= 0;
                _magic += dt;
                if (!_cast) return Key("rite_slot_1") + " uses your first Rite. " + Key("class_action") + " is the special power of your class.";
                return _magic < RiteHintSeconds ? Key("rite_panel") + " shows your Rites. " + Key("constellation") + " spends the points you get with each level." : null;
            }
            if (!_s.Quests.HasFlag(GameSession.WatchmanFlag))
                return Key("move_up") + Key("move_left") + Key("move_down") + Key("move_right") + " to walk. " + Key("interact") + " to talk, open and pick up.";
            if (_s.IsFirstWeaponWaiting) return "Stand by the weapon and press " + Key("interact") + " to pick it up.";
            if (_s.Player.Life.Current < _s.Player.Life.Max * Hurt) return Key("tonic_1") + " drinks a tonic and gives back life.";
            foreach (var h in _s.Hazards)
                if (h.Id == "black_ooze" && AiMath.Dist(h.Position, _s.Player.Position) < h.Radius) return "The black ooze slows you and eats at your life. Walk around it.";
            if (_s.Kills < 2) return Key("rite_slot_1") + " attacks towards the mouse. Hold it to keep attacking.";
            return _rolled || _s.Kills > 12 ? null : Key("dodge") + " rolls out of the way. Use it when something is about to hit you.";
        }
    }
}
