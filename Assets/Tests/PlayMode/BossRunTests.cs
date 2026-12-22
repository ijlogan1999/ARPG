using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DrownedStar.Core.AI;
using DrownedStar.Core.Quests;
using DrownedStar.Core.Entities;
using DrownedStar.Game.World;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.TestTools;

namespace DrownedStar.Tests
{
    /// <summary>
    /// The same player against the boss of a zone, once per round, until one of them is dead. It knows each fight's trick as
    /// ENEMIES.md describes it. One line per fight goes to Logs/boss.csv. Runs only with DS_BOT set (zone:level).
    /// </summary>
    public sealed partial class BotRunTests
    {
        private const float FightLimit = 600;
        private Vector3? _go;
        private bool _hold, _rollNow;
        private float _beamWas;
        private double _lost;
        private readonly System.Collections.Generic.List<(TelegraphRequest t, float at)> _waves = new System.Collections.Generic.List<(TelegraphRequest, float)>();

        [UnityTest, Timeout(3600000)]
        public IEnumerator BossRun([NUnit.Framework.Range(1, 3)] int round)
        {
            if (System.Environment.GetEnvironmentVariable("DS_BOT") == null) Assert.Ignore("set DS_BOT to zone:level");
            yield return SkipTalk();
            if (_zone == "z05_cistern") { Begin("quest_m05_the_tide_bishop"); yield return Reload(); yield return SkipTalk(); }
            var session = _game.Session;
            if (session.HasMagic) { Outfit(session); Spend(session); }
            else yield return TakeFirstWeapon(session);
            session.Player.SyncPools();
            session.Player.Life.Fill();
            foreach (AiAgent a in session.Director.Agents.ToList()) if (!(a.Behaviour is EncounterBehaviour)) a.Despawn("test");
            if (_zone == "z02b_lighthouse")
            {
                Interactable up = _game.Zone.Interactables.Single(i => i.Kind == InteractKind.Stairs && i.Label.StartsWith("Climb"));
                _game.PlayerBody.Warp(up.transform.position);
                yield return Frames(5);
                _game.Use(up);
            }
            else if (!session.HasMagic)
            {
                _game.Use(_game.Zone.Interactables.First(i => i.Kind == InteractKind.Stairs));
                yield return Frames(30);
                _game.PlayerBody.Warp(new Vector3(27.5f, 0, 450));
            }
            else _game.PlayerBody.Warp(_zone == "z03_hollow_fields" ? new Vector3(262, 0, 36) : _zone == "z04_st_brine" ? new Vector3(203, 0, 436) : new Vector3(198, 0, 35));
            for (int i = 0; i < 900 && session.Boss == null; i++) { if (_game.Screens.OpenCount > 0) yield return SkipTalk(); yield return null; }
            AiAgent boss = session.Boss;
            Assert.IsNotNull(boss, "the fight did not start");

            _lost = _taken = _biggest = _dealt = 0; _hits = _kills = _drunk = _rolls = 0; _worst = ""; _by.Clear(); _marks.Clear(); _waves.Clear(); _spent.Clear();
            session.PlayerHit += (request, result) =>
            {
                double d = result.Damage.Total;
                if (d <= 0) return;
                _hits++;
                _taken += d;
                _lost += result.LifeLost;
                string who = request.Attack?.Id ?? "?";
                _by[who] = (_by.TryGetValue(who, out double was) ? was : 0) + d;
                if (d > _biggest) { _biggest = d; _worst = who; }
            };
            session.MonsterHit += h => { _dealt += h.Result.Damage.Total; if (h.Result.Killed) _kills++; };
            var path = new NavMeshPath();
            double life = session.Player.Life.Max, low = 1, sanity = 100;
            float start = Time.time, lastPicture = 0, note = 0;
            string course = "";
            var arena = new Vector3((float)boss.Home.X, 0, (float)boss.Home.Z);
            while (boss.Monster.IsAlive && session.Player.IsAlive && Time.time - start < FightLimit)
            {
                if (_game.Screens.OpenCount > 0) yield return SkipTalk();
                Transform body = _game.PlayerBody.transform;
                low = System.Math.Min(low, session.Player.Life.Current / life);
                if (Time.time > note)
                {
                    note = Time.time + 20;
                    course += " " + (boss.LifeFraction * 100).ToString("0") + "/" + (session.Player.Life.Current / life * 100).ToString("0");
                }
                sanity = System.Math.Min(sanity, session.Player.SanitySystem.Value);
                foreach (TelegraphRequest t in session.Director.Telegraphs)
                {
                    if (t.Area.Shape != TelegraphShape.SafeRing) _marks.Add((t.Area, Time.time + 0.3f, Time.time + (float)(t.Delay + t.Duration)));
                    _waves.Add((t, Time.time));
                }
                // Bolts in flight: a step to the side is enough.
                foreach (AttackRequest r in session.Director.Attacks) if (r.ImpactDelay > 0.25) _marks.Add((r.Area, Time.time + 0.2f, Time.time + (float)r.ImpactDelay));
                _marks.RemoveAll(m => m.until < Time.time);
                _waves.RemoveAll(w => w.at + w.t.Delay + w.t.Duration + w.t.Travel + 0.2 < Time.time);
                bool singers = boss.Behaviour is TideBishopBehaviour && _game.Enemies.Any(e => e.Key.Monster.IsAlive && e.Key.Engaged && !e.Key.IsPhantom && e.Key.Profile.Enemy.Id == "enemy_hearer");
                float reachAdd = singers ? (_class == "zealot" ? 9 : 60) : _class == "zealot" ? 3.5f : 6;
                var near = _game.Enemies.Where(e => e.Key.Monster.IsAlive && e.Key.State != AiState.Hidden && (e.Key.Engaged || e.Key == boss))
                    .Where(e => !(e.Key == boss && boss.Monster.Invulnerable) || _game.Enemies.Count(o => o.Key.Monster.IsAlive && o.Key.Engaged) < 2)
                    .OrderBy(e => { float d = Flat(e.Value.transform.position - body.position).magnitude; return e.Key == boss ? reachAdd : d; })
                    .Select(e => e.Value.transform.position).ToList();
                Trick(session, boss, body);
                float toBoss = near.Count == 0 ? 0 : Flat(boss.Monster.Position.ToVector() - body.position).magnitude;
                bool atBoss = near.Count > 0 && Flat(near[0] - boss.Monster.Position.ToVector()).magnitude < 0.5f;
                string now = _go.HasValue || _hold ? "light" : WayOut(body.position) != Vector3.zero ? "dodging" : near.Count == 0 ? "waiting" : !atBoss ? "others" : toBoss > (_class == "zealot" ? 2.7f : 10) ? "walking" : "hitting";
                _spent[now] = (_spent.TryGetValue(now, out float so) ? so : 0) + Time.deltaTime;
                Play(session, body, near, arena, path);
                if (round == 1 && Time.time - start > lastPicture + 40 && lastPicture < 200) { lastPicture = Time.time - start; yield return Capture("boss_" + _zone.Substring(0, 3) + "_" + _class + "_" + (int)lastPicture); }
                yield return null;
            }
            Send(Vector3.zero, false);
            string by = string.Join(" ", _by.OrderByDescending(b => b.Value).Take(5).Select(b => b.Key.Replace("atk_", "") + "=" + (b.Value / life * 100).ToString("0")));
            File.AppendAllText("Logs/boss.csv", string.Join(",", boss.Profile.Enemy.Id.Replace("enemy_", ""), _class, round, session.Player.Level, !boss.Monster.IsAlive ? "WIN" : !session.Player.IsAlive ? "LOSS" : "SLOW",
                (Time.time - start).ToString("0"), (boss.LifeFraction * 100).ToString("0") + "% left", (_lost / life * 100).ToString("0") + "+" + ((_taken - _lost) / life * 100).ToString("0") + " ward", (low * 100).ToString("0"), "sanity " + sanity.ToString("0"), _drunk + " tonics", _rolls + " rolls", (_dealt / (Time.time - start)).ToString("0") + " dps", by, "time " + string.Join(" ", _spent.OrderByDescending(s => s.Value).Select(s => s.Key + "=" + (s.Value / (Time.time - start) * 100).ToString("0"))), "every 20 s boss/me:" + course) + "\n");
            Debug.Log("[Boss] life lost " + (_lost / life * 100).ToString("0") + "%, boss life " + boss.Monster.Life.Max.ToString("0") + ", player life " + life.ToString("0") + ", ward " + session.Player.Ward.Max.ToString("0"));
            _go = null; _hold = _rollNow = false;
        }

        // What ENEMIES.md tells the player to do in each fight.
        private void Trick(Core.Session.GameSession session, AiAgent boss, Transform body)
        {
            _go = null;
            _hold = _rollNow = false;
            Vector3 me = body.position;
            foreach ((TelegraphRequest t, float at) in _waves)
            {
                float lands = at + (float)(t.Delay + t.Duration), far = Flat(me - t.Area.Origin.ToVector()).magnitude;
                if (t.Area.Shape == TelegraphShape.SafeRing)
                {
                    if (far < t.Area.InnerRadius + 1 || far > t.Area.InnerRadius + 4) _go = t.Area.Origin.ToVector() + Flat(me - t.Area.Origin.ToVector()).normalized * (float)(t.Area.InnerRadius + 2.5);
                }
                else if (t.Area.Shape == TelegraphShape.Ring && t.Travel > 0 && Time.time > lands)
                {
                    float front = (float)t.Area.Radius * (Time.time - lands) / (float)t.Travel;
                    if (t.AttackId == "atk_crane_return_of_the_tide") front = (float)t.Area.Radius - front;
                    if (Mathf.Abs(front - far) < 1.6f) _rollNow = true;
                }
            }
            if (boss.Behaviour is WreckCaptainBehaviour captain && captain.BeamActive)
            {
                // Against the turning of the beam, and a roll through it.
                Vector3 centre = captain.BeamArea(boss).Origin.ToVector(), beam = captain.BeamArea(boss).Direction.ToVector(), out_ = Flat(me - centre);
                float angle = Mathf.Atan2(beam.x, beam.z) * Mathf.Rad2Deg, turn = Mathf.DeltaAngle(_beamWas, angle);
                _beamWas = angle;
                float ahead = Mathf.DeltaAngle(angle, Mathf.Atan2(out_.x, out_.z) * Mathf.Rad2Deg) * Mathf.Sign(turn);
                if (ahead > -4 && ahead < 40)
                {
                    _go = me + Vector3.Cross(Vector3.up, out_).normalized * (-Mathf.Sign(turn) * 3);
                    if (ahead < 16) _rollNow = true;
                }
            }
            if (!(boss.Behaviour is IBrazierFight fight)) return;
            string doing = boss.CurrentAttack?.Id;
            bool wantsLight = boss.Behaviour is LanternDeaconBehaviour d ? d.LightsOut : doing == "atk_crane_the_star_notices" || doing == "atk_crane_sermon_of_the_deep";
            if (!wantsLight) return;
            bool relight = boss.Behaviour is LanternDeaconBehaviour;
            int best = -1;
            for (int i = 0; i < fight.Braziers.Count; i++)
                if (fight.Braziers[i].Lit != relight && (best < 0 || Flat(fight.Braziers[i].Position.ToVector() - me).magnitude < Flat(fight.Braziers[best].Position.ToVector() - me).magnitude)) best = i;
            if (best < 0) return;
            Vector3 light = fight.Braziers[best].Position.ToVector();
            if (relight && Flat(light - me).magnitude < 2.2f)
            {
                _hold = true;
                if (Time.time > _lightAt)
                {
                    _lightAt = Time.time + (float)fight.BrazierLightSeconds + 0.5f;
                    _game.Use(_game.Zone.Interactables.First(i => i.Kind == InteractKind.Brazier && i.Id == best.ToString()));
                }
            }
            else if (relight || Flat(light - me).magnitude > fight.BrazierRadius - 1.5) _go = light + Flat(me - light).normalized * 1.8f;
        }

        private float _lightAt;
        private readonly Dictionary<string, float> _spent = new Dictionary<string, float>();

        private void Begin(string quest)
        {
            QuestSystem q = _game.Session.Quests;
            var def = _game.Session.Db.Quests.Get(quest);
            foreach (string before in def.RequiresComplete.Concat(def.RequiresActive))
            {
                if (q.GetState(before) == QuestState.Complete) continue;
                Begin(before);
                foreach (var o in _game.Session.Db.Quests.Get(before).Objectives) q.CompleteObjective(o.Id);
                q.TryTurnIn(before);
            }
            q.TryStart(quest);
            while (_game.Session.PendingRewards.Count > 0) _game.Session.ChooseReward(_game.Session.PendingRewards[0].Options[0].InstanceId);
        }

        private IEnumerator Reload()
        {
            Game.GameBootstrap.Load(new Game.GameLaunch { ClassId = _class, Save = _game.Session.Save() }, _game.Session.Db);
            yield return Frames(10);
            _game = Object.FindFirstObjectByType<Game.GameBootstrap>();
            Use(_game.Screens);
            _panel.clearColor = false;
            yield return Frames(3);
        }
    }

    internal static class Points
    {
        public static Vector3 ToVector(this Position3 p) => new Vector3((float)p.X, 0, (float)p.Z);
    }
}
