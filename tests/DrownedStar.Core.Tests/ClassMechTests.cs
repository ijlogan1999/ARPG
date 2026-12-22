using DrownedStar.Core.ClassMechanics;
using DrownedStar.Core.Combat;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Skills;
using DrownedStar.Core.Stats;
using Xunit;

namespace DrownedStar.Core.Tests
{
    /// <summary>Class signature mechanics and the keystones that touch them, with CLASSES.md / classes.json numbers.</summary>
    public class ClassMechTests
    {
        private static GameDatabase Db => SkillTestKit.Db;

        private static void AddNode(StatCollection stats, string nodeId)
        {
            foreach (StatMod m in Db.Nodes.Get(nodeId).Mods) stats.AddModifier(StatModifier.FromData(m, nodeId));
        }

        // ---------------------------------------------------------------- Marginalia

        [Theory]
        [InlineData(SanityState.Lucid, 1)]
        [InlineData(SanityState.Unsettled, 3)]
        [InlineData(SanityState.Fractured, 4)]
        [InlineData(SanityState.Mad, 5)]
        [InlineData(SanityState.Breakdown, 0)]
        public void Marginalia_CapByState(SanityState state, int cap)
        {
            var m = Marginalia.FromDatabase(Db, SkillTestKit.Stats());
            m.SetSanityState(state);
            for (int i = 0; i < 10; i++) m.OnSpellCast();
            Assert.Equal(cap, m.Stacks);
        }

        [Fact]
        public void Marginalia_UnboundMind_PlusOneStack()
        {
            StatCollection s = SkillTestKit.Stats();
            AddNode(s, "node_s_ks");
            var m = Marginalia.FromDatabase(Db, s);
            m.SetSanityState(SanityState.Mad);
            Assert.Equal(6, m.MaxStacks);
            m.SetSanityState(SanityState.Breakdown);
            Assert.Equal(0, m.MaxStacks);
        }

        [Fact]
        public void Marginalia_PerStackMods_DropWithState_AndDecay()
        {
            StatCollection s = SkillTestKit.Stats();
            double spell = s.Get("spell_damage_pct"), cast = s.Get("cast_speed_pct");
            var m = Marginalia.FromDatabase(Db, s);
            m.SetSanityState(SanityState.Mad);
            for (int i = 0; i < 5; i++) m.OnSpellCast();
            Assert.Equal(spell + 25, s.Get("spell_damage_pct"), 9);
            Assert.Equal(cast + 10, s.Get("cast_speed_pct"), 9);
            m.SetSanityState(SanityState.Unsettled);
            Assert.Equal(3, m.Stacks);
            Assert.Equal(spell + 15, s.Get("spell_damage_pct"), 9);
            m.Tick(3.9);
            Assert.Equal(3, m.Stacks);
            m.Tick(0.1);
            Assert.Equal(2, m.Stacks);
            m.Tick(8);
            Assert.Equal(0, m.Stacks);
            Assert.Equal(spell, s.Get("spell_damage_pct"), 9);
            m.OnSpellCast();
            m.Tick(3.9);
            Assert.Equal(1, m.Stacks); // decay timer restarted by the cast
        }

        [Theory]
        [InlineData(SanityState.Unsettled, 3, 6, 70)]
        [InlineData(SanityState.Fractured, 4, 8, 80)]
        [InlineData(SanityState.Mad, 5, 10, 90)]
        public void Annotate_CostAndEchoDamage(SanityState state, int stacks, double cost, double echoPct)
        {
            var m = Marginalia.FromDatabase(Db, SkillTestKit.Stats());
            m.SetSanityState(state);
            for (int i = 0; i < stacks; i++) m.OnSpellCast();
            Assert.Equal(AnnotateResult.Ok, m.TryAnnotate(50, out double paid));
            Assert.Equal(cost, paid, 9);
            Assert.Equal(echoPct, m.EchoDamagePct, 9);
            Assert.Equal(0, m.Stacks);
            Assert.True(m.EchoArmed);
            Assert.True(m.TryConsumeEcho(out double pct, out double delay));
            Assert.Equal(echoPct, pct, 9);
            Assert.Equal(0.35, delay, 9);
            Assert.False(m.TryConsumeEcho(out _, out _));
        }

        [Fact]
        public void Annotate_SixStacksCapsAt100_AndGates()
        {
            StatCollection s = SkillTestKit.Stats();
            AddNode(s, "node_s_ks");
            var m = Marginalia.FromDatabase(Db, s);
            m.SetSanityState(SanityState.Fractured);
            m.OnSpellCast(); m.OnSpellCast();
            Assert.Equal(AnnotateResult.NotEnoughStacks, m.TryAnnotate(50, out _));
            m.OnSpellCast();
            Assert.Equal(AnnotateResult.NotEnoughSanity, m.TryAnnotate(6, out _));
            Assert.Equal(AnnotateResult.Ok, m.TryAnnotate(6.5, out _));
            for (int i = 0; i < 3; i++) m.OnSpellCast();
            Assert.Equal(AnnotateResult.OnCooldown, m.TryAnnotate(50, out _));
            m.Tick(1.0);
            m.SetSanityState(SanityState.Mad);
            for (int i = 0; i < 6; i++) m.OnSpellCast();
            Assert.Equal(6, m.Stacks);
            Assert.Equal(AnnotateResult.Ok, m.TryAnnotate(50, out double cost));
            Assert.Equal(12, cost, 9);
            Assert.Equal(100, m.EchoDamagePct, 9);
            m.Tick(5.0);
            Assert.False(m.EchoArmed); // 5 s window
        }

        // ---------------------------------------------------------------- Chambers

        private static FirearmChambers Chambers(string classId, string baseId, StatCollection s = null)
        {
            var c = FirearmChambers.FromDatabase(Db, s ?? SkillTestKit.Stats(classId), classId);
            c.Equip(SkillTestKit.Weapon(baseId));
            return c;
        }

        [Theory]
        [InlineData("base_service_revolver", 6, 1.1)]
        [InlineData("base_coach_gun", 2, 0.9)]
        [InlineData("base_drum_tommy_gun", 30, 1.6)]
        [InlineData("base_lever_rifle", 5, 1.4)]
        public void Chambers_CapacityAndReloadFromItemBase(string baseId, int capacity, double reload)
        {
            FirearmChambers c = Chambers("gunfighter", baseId);
            Assert.Equal(capacity, c.Capacity);
            Assert.Equal(capacity, c.Rounds);
            Assert.Equal(reload, c.ReloadTimeS, 9);
        }

        [Fact]
        public void Chambers_FlatChambers_TimesFiveForTommy_AndReloadSpeed()
        {
            StatCollection s = SkillTestKit.Stats("gunfighter");
            s.AddModifier(new StatModifier("chamber_count_flat", ModifierKind.Flat, 1, "test"));
            s.AddModifier(new StatModifier("reload_speed_pct", ModifierKind.Flat, 10, "test"));
            Assert.Equal(35, Chambers("gunfighter", "base_drum_tommy_gun", s).Capacity);
            FirearmChambers rev = Chambers("gunfighter", "base_service_revolver", s);
            Assert.Equal(7, rev.Capacity);
            Assert.Equal(1.0, rev.ReloadTimeS, 9);
        }

        [Fact]
        public void Chambers_AutoReloadWhenEmpty_SlowsMovement()
        {
            StatCollection s = SkillTestKit.Stats("gunfighter");
            double move = s.Get("movement_speed_pct");
            FirearmChambers c = Chambers("gunfighter", "base_coach_gun", s);
            Assert.NotNull(c.TryFire(1));
            Assert.NotNull(c.TryFire(1));
            Assert.Null(c.TryFire(1));
            Assert.True(c.IsReloading);
            Assert.Equal(move - 30, s.Get("movement_speed_pct"), 9);
            c.Tick(0.89);
            Assert.True(c.IsReloading);
            c.Tick(0.02);
            Assert.False(c.IsReloading);
            Assert.Equal(2, c.Rounds);
            Assert.Equal(move, s.Get("movement_speed_pct"), 9);
            Assert.False(c.StartReload()); // full
        }

        [Fact]
        public void Chambers_InscribedLastRound_OnlyForGunfighter()
        {
            FirearmChambers g = Chambers("gunfighter", "base_service_revolver");
            for (int i = 0; i < 5; i++) Assert.False(g.TryFire(1).Inscribed);
            ShotInfo last = g.TryFire(1);
            Assert.True(last.Inscribed);
            Assert.True(last.LastRound);
            Assert.Equal("inscription_salt", last.InscriptionId);

            FirearmChambers z = Chambers("zealot", "base_service_revolver");
            Assert.False(z.IsGunfighter);
            for (int i = 0; i < 5; i++) z.TryFire(1);
            Assert.False(z.TryFire(1).Inscribed);
            Assert.Equal(0, z.InscribedCount);
            z.StartReload();
            Assert.Equal(0, z.OnDodge());
        }

        [Fact]
        public void Chambers_InscribedRoundsFlat_ExtendsWindow()
        {
            StatCollection s = SkillTestKit.Stats("gunfighter");
            s.AddModifier(new StatModifier("inscribed_rounds_flat", ModifierKind.Flat, 2, "test"));
            FirearmChambers g = Chambers("gunfighter", "base_service_revolver", s);
            bool[] inscribed = new bool[6];
            for (int i = 0; i < 6; i++) inscribed[i] = g.TryFire(1).Inscribed;
            Assert.Equal(new[] { false, false, false, true, true, true }, inscribed);
        }

        [Theory]
        [InlineData("base_service_revolver", 2)]
        [InlineData("base_coach_gun", 1)]
        [InlineData("base_drum_tommy_gun", 8)]
        [InlineData("base_lever_rifle", 1)]
        public void Chambers_DodgeReload(string baseId, int rounds)
        {
            FirearmChambers g = Chambers("gunfighter", baseId);
            while (g.Rounds > 0) g.TryFire(1);
            g.StartReload();
            Assert.Equal(rounds, g.OnDodge());
            Assert.False(g.IsReloading);
            Assert.Equal(rounds, g.Rounds);
        }

        [Fact]
        public void Chambers_DodgeReloadFlat_TimesFourForTommy_CappedAtCapacity()
        {
            StatCollection s = SkillTestKit.Stats("gunfighter");
            s.AddModifier(new StatModifier("reload_on_dodge_flat", ModifierKind.Flat, 1, "test"));
            FirearmChambers t = Chambers("gunfighter", "base_drum_tommy_gun", s);
            for (int i = 0; i < 20; i++) t.TryFire(1);
            Assert.Equal(12, t.OnDodge());
            FirearmChambers r = Chambers("gunfighter", "base_service_revolver", s);
            r.TryFire(1);
            Assert.Equal(1, r.OnDodge()); // 3 offered, 1 missing
        }

        [Fact]
        public void Inscriptions_UnlockLevels_AndCombatLock()
        {
            FirearmChambers g = Chambers("gunfighter", "base_service_revolver");
            Assert.Single(g.UnlockedInscriptions(1));
            Assert.Equal(2, g.UnlockedInscriptions(4).Count);
            Assert.Equal(3, g.UnlockedInscriptions(8).Count);
            Assert.Equal(4, g.UnlockedInscriptions(11).Count);
            Assert.False(g.SetInscription("inscription_star_metal", 10, false));
            Assert.False(g.SetInscription("inscription_star_metal", 11, true));
            Assert.True(g.SetInscription("inscription_star_metal", 11, false));
            for (int i = 0; i < 5; i++) g.TryFire(1);
            ShotInfo last = g.TryFire(1);
            Assert.Equal(1, last.SanityCost);
        }

        [Fact]
        public void ApplyInscribed_Phosphor_MoreConversionAndBurn()
        {
            FirearmChambers g = Chambers("gunfighter", "base_service_revolver");
            Assert.True(g.SetInscription("inscription_phosphor", 4, false));
            var hit = new HitTemplate { MoreMultiplier = 1 };
            g.ApplyInscribed(hit, new ShotInfo { Inscribed = true, InscriptionId = "inscription_phosphor" });
            Assert.Equal(1.4, hit.MoreMultiplier, 9);
            Assert.Equal(40, hit.AilmentChancePct[(int)AilmentType.Burn], 9);
            Assert.Contains(hit.Conversions, c => c.From == DamageType.Physical && c.To == DamageType.Fire && c.Pct == 50);
            var dmg = SkillHitBuilder.Convert(DamageByType.Of(DamageType.Physical, 10), hit.Conversions);
            Assert.Equal(5, dmg.Physical, 9);
            Assert.Equal(5, dmg.Fire, 9);
        }

        [Fact]
        public void DeadMansHand_ReloadTwentyPercentSlower()
        {
            StatCollection s = SkillTestKit.Stats("gunfighter");
            AddNode(s, "node_g_ks");
            Assert.Equal(1.1 / 0.8, Chambers("gunfighter", "base_service_revolver", s).ReloadTimeS, 9);
        }

        // ---------------------------------------------------------------- Fervour

        [Fact]
        public void Fervour_Gains()
        {
            var f = Fervour.FromDatabase(Db, SkillTestKit.Stats("zealot"));
            Assert.Equal(4, f.OnMeleeAttackHit(1), 9);
            Assert.Equal(12, f.OnMeleeAttackHit(5), 9); // capped per attack
            Assert.Equal(8, f.OnKill(), 9);
            Assert.Equal(5, f.OnHitTaken(10, 100), 9); // 10 % of max life -> 5
            Assert.Equal(29, f.Value, 9);
            f.Add(500);
            Assert.Equal(100, f.Value, 9);
        }

        [Fact]
        public void Fervour_GainPct_Scales()
        {
            StatCollection s = SkillTestKit.Stats("zealot");
            s.AddModifier(new StatModifier("fervour_gain_pct", ModifierKind.Flat, 50, "test"));
            var f = Fervour.FromDatabase(Db, s);
            Assert.Equal(18, f.OnMeleeAttackHit(3), 9);
        }

        [Fact]
        public void Fervour_DecayAfterFourSecondsIdle()
        {
            var f = Fervour.FromDatabase(Db, SkillTestKit.Stats("zealot"));
            f.OnMeleeAttackHit(3);
            f.OnKill(); // 20
            f.Tick(4.0);
            Assert.Equal(20, f.Value, 9);
            f.Tick(1.0);
            Assert.Equal(12, f.Value, 9);
            f.OnMeleeAttackHit(1); // resets idle
            f.Tick(3.0);
            Assert.Equal(16, f.Value, 9);
            f.Tick(10);
            Assert.Equal(0, f.Value, 9);
        }

        [Fact]
        public void Fervour_MeleeDamagePer10()
        {
            StatCollection s = SkillTestKit.Stats("zealot");
            double baseMelee = s.Get("melee_damage_pct"), baseTaken = s.Get("damage_taken_pct");
            var f = Fervour.FromDatabase(Db, s);
            f.Add(59);
            Assert.Equal(baseMelee + 20, s.Get("melee_damage_pct"), 9);
            f.Add(41);
            Assert.Equal(baseMelee + 40, s.Get("melee_damage_pct"), 9);
            Assert.Equal(baseTaken - 20, s.Get("damage_taken_pct"), 9);
        }

        [Fact]
        public void Fervour_SanityShield()
        {
            StatCollection s = SkillTestKit.Stats("zealot");
            var f = Fervour.FromDatabase(Db, s);
            f.Add(20);
            Assert.Equal(0, f.AbsorbSanityLoss(3), 9);
            Assert.Equal(8, f.Value, 9);
            Assert.Equal(3, f.AbsorbSanityLoss(5), 9); // 8 Fervour pays 2 sanity
            Assert.Equal(0, f.Value, 9);
            f.Add(3);
            Assert.Equal(1, f.AbsorbSanityLoss(1), 9); // below 4: no shield
            f.Add(20);
            Assert.Equal(5, f.AbsorbSanityLoss(5, bypass: true), 9);

            s.AddModifier(new StatModifier("fervour_sanity_absorb_pct", ModifierKind.Flat, 25, "test"));
            Assert.Equal(3.2, f.FervourPerSanity, 9);
            f.Add(100);
            f.AbsorbSanityLoss(10);
            Assert.Equal(68, f.Value, 9);
        }

        [Fact]
        public void Testify_DamageRestoreCooldown()
        {
            var f = Fervour.FromDatabase(Db, SkillTestKit.Stats("zealot"));
            f.Add(59);
            Assert.Null(f.TryTestify());
            f.Add(41);
            TestifyResult r = f.TryTestify();
            Assert.Equal(100, r.FervourConsumed, 9);
            Assert.Equal(190, r.DamagePctOfMainHand, 9);
            Assert.Equal(10, r.SanityRestore, 9);
            Assert.Equal(4, r.RadiusM, 9);
            Assert.Equal(0.8, r.StunS, 9);
            Assert.Equal(40, r.HeavyPoiseDamage, 9);
            Assert.Equal(0.6, r.CastTimeS, 9);
            Assert.Equal(0, f.Value, 9);
            f.Add(100);
            Assert.Null(f.TryTestify());
            f.Tick(6); // cooldown over; idle 6 s -> 2 s of decay at 8/s -> 84 Fervour
            TestifyResult r2 = f.TryTestify();
            Assert.Equal(84, r2.FervourConsumed, 9);
            Assert.Equal(174, r2.DamagePctOfMainHand, 9);
            Assert.Equal(8, r2.SanityRestore, 9);
        }

        // ---------------------------------------------------------------- keystone dodges

        [Fact]
        public void Dodge_DefaultRoll()
        {
            DodgeAction d = DodgeResolver.Resolve(SkillTestKit.Stats(), SanityState.Lucid, Db.Constants.Movement.Dodge);
            Assert.Equal(DodgeKind.Roll, d.Kind);
            Assert.Equal(4.0, d.DistanceM, 9);
            Assert.Equal(0.5, d.CooldownS, 9);
            Assert.Equal(0.05, d.IFrameStartS, 9);
            Assert.Equal(0.35, d.IFrameEndS, 9);
        }

        [Fact]
        public void WrongAngles_Blink()
        {
            StatCollection s = SkillTestKit.Stats();
            AddNode(s, "node_sg_ks");
            DodgeAction d = DodgeResolver.Resolve(s, SanityState.Fractured, Db.Constants.Movement.Dodge);
            Assert.Equal(DodgeKind.Blink, d.Kind);
            Assert.Equal(6, d.DistanceM, 9);
            Assert.Equal(0.25, d.IFrameEndS, 9);
            Assert.Equal(3, d.SanityCost, 9);
            Assert.Equal(0.5 / 1.3, d.CooldownS, 9);
            Assert.False(d.SpawnPhantomAtOrigin);
            Assert.True(DodgeResolver.Resolve(s, SanityState.Mad, Db.Constants.Movement.Dodge).SpawnPhantomAtOrigin);
        }

        [Fact]
        public void UnbendingVow_Brace()
        {
            StatCollection s = SkillTestKit.Stats("zealot");
            AddNode(s, "node_z_ks");
            DodgeAction d = DodgeResolver.Resolve(s, SanityState.Lucid, Db.Constants.Movement.Dodge);
            Assert.Equal(DodgeKind.Brace, d.Kind);
            Assert.Equal(1.0, d.DurationS, 9);
            Assert.Equal(0, d.DistanceM, 9);

            var f = Fervour.FromDatabase(Db, s);
            var brace = new BraceState(s, Db.Constants.Movement.Dodge.Brace, f);
            double taken = s.GetMoreMultiplier("damage_taken_pct");
            brace.Start();
            Assert.Equal(taken * 0.5, s.GetMoreMultiplier("damage_taken_pct"), 9);
            Assert.True(s.IsSet("stagger_immune"));
            Assert.Equal(10, brace.OnHitTaken(), 9);
            brace.Tick(1.0);
            Assert.False(brace.IsActive);
            Assert.Equal(0, brace.OnHitTaken(), 9);
            Assert.False(s.IsSet("stagger_immune"));
            Assert.Equal(taken, s.GetMoreMultiplier("damage_taken_pct"), 9);
        }
    }
}
