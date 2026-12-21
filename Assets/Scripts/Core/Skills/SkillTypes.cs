using System;
using System.Collections.Generic;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using Newtonsoft.Json.Linq;

namespace DrownedStar.Core.Skills
{
    /// <summary>Why a Rite could or could not be used.</summary>
    public enum SkillUseResult
    {
        /// <summary>Started.</summary>
        Ok,
        /// <summary>Slot is empty (or the slot index is out of range).</summary>
        NoRite,
        /// <summary>Still on cooldown.</summary>
        OnCooldown,
        /// <summary>Not enough Will.</summary>
        NotEnoughWill,
        /// <summary>The Rite costs sanity and current sanity is at or below the cost (SKILLS 3).</summary>
        NotEnoughSanity,
        /// <summary>Wrong or missing weapon (firearm / melee-or-unarmed requirement).</summary>
        WeaponRequirement,
        /// <summary>The firearm is empty or reloading; a reload was started if it was not already running.</summary>
        Reloading,
        /// <summary>Character cannot act (frozen, stunned, Breakdown, dead).</summary>
        CannotAct,
    }

    /// <summary>Behaviour types from <c>rites.json behaviours[].type</c> (SKILLS 5.2).</summary>
    public enum BehaviourType
    {
        /// <summary><c>projectile</c></summary>
        Projectile,
        /// <summary><c>area</c></summary>
        Area,
        /// <summary><c>ground_effect</c></summary>
        GroundEffect,
        /// <summary><c>melee_arc</c></summary>
        MeleeArc,
        /// <summary><c>channel</c></summary>
        Channel,
        /// <summary><c>dash</c></summary>
        Dash,
        /// <summary><c>summon</c></summary>
        Summon,
        /// <summary><c>trap</c></summary>
        Trap,
        /// <summary><c>totem</c></summary>
        Totem,
        /// <summary><c>buff</c></summary>
        Buff,
        /// <summary><c>aura</c></summary>
        Aura,
        /// <summary><c>curse</c></summary>
        Curse,
    }

    /// <summary>Payload kinds from <c>rites.json payloads[].kind</c>.</summary>
    public enum PayloadKind
    {
        /// <summary><c>spell</c>: fixed damage by level.</summary>
        Spell,
        /// <summary><c>attack</c>: weapon roll × weapon_damage_pct + added damage.</summary>
        Attack,
        /// <summary><c>base</c>: fixed damage by level, tagged attack/trap (thrown objects, traps).</summary>
        Base,
        /// <summary><c>minion</c>: a minion's hit.</summary>
        Minion,
        /// <summary><c>ward</c>: grants Ward.</summary>
        Ward,
        /// <summary><c>none</c>: status, taunt or utility only.</summary>
        None,
    }

    /// <summary>When the presentation layer should spawn a <see cref="SpawnRequest"/>.</summary>
    public enum SpawnTrigger
    {
        /// <summary>At the Rite's release/hit event (or the behaviour's own <c>hit_at_s</c>/<c>fire_at_s</c>).</summary>
        OnCast,
        /// <summary>When the parent behaviour (a lobbed projectile or a dash) lands.</summary>
        OnLand,
        /// <summary>When the parent behaviour ends (area resolved, sweep finished), after <see cref="SpawnRequest.DelayS"/>.</summary>
        OnEnd,
        /// <summary>When the Rite's buff is broken (Threshold Ward nova).</summary>
        OnBuffBroken,
        /// <summary>When the parent trap triggers.</summary>
        OnTrigger,
        /// <summary>Once per channel tick (emitted by <see cref="ISkillRuntime.Tick"/>).</summary>
        ChannelTick,
    }

    /// <summary>How the crit roll of a hit is constrained (Dead Man's Hand).</summary>
    public enum CritPolicy
    {
        /// <summary>Normal crit roll.</summary>
        Normal,
        /// <summary>Always crits (Dead Man's Hand: last round of the cylinder).</summary>
        Always,
        /// <summary>Never crits (Dead Man's Hand: every other hit).</summary>
        Never,
    }

    /// <summary>Outcome of a Rite panel change.</summary>
    public enum RitePanelResult
    {
        /// <summary>Done.</summary>
        Ok,
        /// <summary>Slot or socket index out of range.</summary>
        InvalidSlot,
        /// <summary>The id is not a Rite / Glyph, or the item is of the wrong kind.</summary>
        UnknownItem,
        /// <summary>The Rite belongs to another class (D41).</summary>
        WrongClass,
        /// <summary>Character level is below the Rite's unlock level.</summary>
        LevelTooLow,
        /// <summary>No Rite in the slot.</summary>
        NoRite,
        /// <summary>The Glyph's tags do not fit the Rite.</summary>
        GlyphIncompatible,
        /// <summary>The same Glyph id is already socketed in this Rite.</summary>
        GlyphDuplicate,
        /// <summary>The Rite is already in another slot.</summary>
        AlreadySlotted,
        /// <summary>Swapping is locked (in combat outside a safe haven).</summary>
        Locked,
    }

    /// <summary>One damage conversion: <see cref="Pct"/> % of <see cref="From"/> becomes <see cref="To"/>.</summary>
    public readonly struct DamageConversion
    {
        /// <summary>Source type.</summary>
        public readonly DamageType From;
        /// <summary>Target type (must come later in the conversion order).</summary>
        public readonly DamageType To;
        /// <summary>Percentage.</summary>
        public readonly double Pct;

        /// <summary>Creates a conversion.</summary>
        public DamageConversion(DamageType from, DamageType to, double pct) { From = from; To = to; Pct = pct; }

        /// <inheritdoc/>
        public override string ToString() => Pct + "% " + From + " -> " + To;
    }

    /// <summary>
    /// An active Insight or Glyph op as read from data (op id plus <c>value</c>, <c>ref</c>, <c>params</c>). Numeric
    /// ops are already folded into the resolved numbers; bespoke ops the behaviour layer implements (e.g.
    /// <c>area_follows</c>, <c>ground_effect_seek_mps</c>) are read from <see cref="SkillInstance.Ops"/>.
    /// </summary>
    public sealed class ActiveOp
    {
        /// <summary>Op id (stat id or insight_ops id).</summary>
        public string Op { get; }
        /// <summary>Numeric value, or null.</summary>
        public double? Value { get; }
        /// <summary>Referenced payload / behaviour / target id, or null.</summary>
        public string Ref { get; }
        /// <summary>Free-form params, or null.</summary>
        public JObject Params { get; }
        /// <summary>Where it came from: <c>insight:2</c>, <c>insight:3</c> or <c>glyph:&lt;id&gt;</c>.</summary>
        public string Origin { get; }

        /// <summary>Stat modifiers carried by the op (<c>status_add</c>, <c>self_buff</c>), never null.</summary>
        public IReadOnlyList<StatMod> Mods { get; }

        /// <summary>Creates an op.</summary>
        public ActiveOp(string op, double? value, string reference, JObject parameters, string origin, IReadOnlyList<StatMod> mods = null)
        {
            Mods = mods ?? Array.Empty<StatMod>();
            Op = op ?? throw new ArgumentNullException(nameof(op));
            Value = value;
            Ref = reference;
            Params = parameters;
            Origin = origin;
        }

        /// <summary>Reads a numeric param, or <paramref name="fallback"/>.</summary>
        public double Param(string key, double fallback = 0)
        {
            JToken t = Params?[key];
            return t != null && (t.Type == JTokenType.Integer || t.Type == JTokenType.Float) ? (double)t : fallback;
        }

        /// <summary>Reads a string param, or null.</summary>
        public string ParamText(string key)
        {
            JToken t = Params?[key];
            return t != null && t.Type == JTokenType.String ? (string)t : null;
        }

        /// <inheritdoc/>
        public override string ToString() => Op + (Value.HasValue ? "=" + Value.Value : "") + (Ref != null ? " ref=" + Ref : "") + " [" + Origin + "]";
    }

    /// <summary>Data-id conversions for the skill enums.</summary>
    public static class SkillIds
    {
        /// <summary>Parses a behaviour type id; throws on unknown ids.</summary>
        public static BehaviourType ParseBehaviour(string id)
        {
            switch (id)
            {
                case "projectile": return BehaviourType.Projectile;
                case "area": return BehaviourType.Area;
                case "ground_effect": return BehaviourType.GroundEffect;
                case "melee_arc": return BehaviourType.MeleeArc;
                case "channel": return BehaviourType.Channel;
                case "dash": return BehaviourType.Dash;
                case "summon": return BehaviourType.Summon;
                case "trap": return BehaviourType.Trap;
                case "totem": return BehaviourType.Totem;
                case "buff": return BehaviourType.Buff;
                case "aura": return BehaviourType.Aura;
                case "curse": return BehaviourType.Curse;
                default: throw new ArgumentException("Unknown behaviour type '" + id + "'.");
            }
        }

        /// <summary>Parses a payload kind id; throws on unknown ids.</summary>
        public static PayloadKind ParsePayloadKind(string id)
        {
            switch (id)
            {
                case "spell": return PayloadKind.Spell;
                case "attack": return PayloadKind.Attack;
                case "base": return PayloadKind.Base;
                case "minion": return PayloadKind.Minion;
                case "ward": return PayloadKind.Ward;
                case "none": return PayloadKind.None;
                default: throw new ArgumentException("Unknown payload kind '" + id + "'.");
            }
        }

        /// <summary>The data id of a behaviour type.</summary>
        public static string ToId(this BehaviourType t)
        {
            switch (t)
            {
                case BehaviourType.GroundEffect: return "ground_effect";
                case BehaviourType.MeleeArc: return "melee_arc";
                default: return t.ToString().ToLowerInvariant();
            }
        }
    }
}
