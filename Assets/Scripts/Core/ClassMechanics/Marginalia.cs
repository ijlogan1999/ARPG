using System;
using DrownedStar.Core.Data;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Stats;

namespace DrownedStar.Core.ClassMechanics
{
    /// <summary>Outcome of <see cref="Marginalia.TryAnnotate"/>.</summary>
    public enum AnnotateResult
    {
        /// <summary>Stacks consumed; the next spell within the window echoes.</summary>
        Ok,
        /// <summary>Fewer than the minimum stacks.</summary>
        NotEnoughStacks,
        /// <summary>Annotate is on cooldown.</summary>
        OnCooldown,
        /// <summary>Current sanity is at or below the sanity cost (Annotate never causes Breakdown by itself).</summary>
        NotEnoughSanity,
    }

    /// <summary>
    /// The Occult Scholar's Marginalia (CLASSES 1, <c>classes.json occult_scholar.signature</c>): +1 stack per spell
    /// Rite cast, cap by sanity state (+<c>marginalia_max_stacks</c>, Unbound Mind gives +1), +5 % spell damage and
    /// +2 % cast speed per stack (applied to the owner's sheet under <see cref="ModifierSource"/>), decay 1 stack per
    /// 4 s without a spell cast, and Annotate: consume ≥ 3 stacks for an Echo of the next spell (40 % + 10 % per
    /// stack, cap 100 %) at 2 Sanity per stack.
    /// </summary>
    public sealed class Marginalia
    {
        /// <summary>Modifier source for the per-stack bonuses.</summary>
        public const string ModifierSource = "class:occult_scholar:marginalia";

        private readonly ClassSignature _sig;
        private readonly StatCollection _stats;
        private readonly int[] _capByState = new int[5];
        private double _sinceCast;
        private double _annotateCooldown;
        private double _echoWindow;
        private int _appliedStacks = -1;

        /// <summary>Creates the mechanic for an owner's stat sheet.</summary>
        public Marginalia(ClassSignature signature, StatCollection ownerStats)
        {
            _sig = signature ?? throw new ArgumentNullException(nameof(signature));
            if (_sig.Id != "marginalia" || _sig.Annotate == null) throw new ArgumentException("signature '" + _sig.Id + "' is not marginalia");
            _stats = ownerStats ?? throw new ArgumentNullException(nameof(ownerStats));
            foreach (ClassSignatureMaxStacksByState r in _sig.MaxStacksByState)
                _capByState[(int)GameIds.ParseSanityState(r.SanityState)] = (int)r.MaxStacks;
            Refresh();
        }

        /// <summary>Creates the mechanic from the database's <c>occult_scholar</c> class.</summary>
        public static Marginalia FromDatabase(GameDatabase db, StatCollection ownerStats) =>
            new Marginalia(db.Classes.Get("occult_scholar").Signature, ownerStats);

        /// <summary>Current stacks.</summary>
        public int Stacks { get; private set; }

        /// <summary>Current sanity state (set by the sanity system on threshold change).</summary>
        public SanityState State { get; private set; } = SanityState.Lucid;

        /// <summary>Cap for the current state: data cap + <c>marginalia_max_stacks</c> (Breakdown: always 0).</summary>
        public int MaxStacks => State == SanityState.Breakdown ? 0 : _capByState[(int)State] + Math.Max(0, _stats.GetInt("marginalia_max_stacks"));

        /// <summary>Seconds of Annotate cooldown left.</summary>
        public double AnnotateCooldownRemaining => _annotateCooldown;

        /// <summary>True while an Annotate echo waits for the next spell.</summary>
        public bool EchoArmed => _echoWindow > 0;

        /// <summary>Echo damage % of the armed echo.</summary>
        public double EchoDamagePct { get; private set; }

        /// <summary>Delay (s) between a spell and its echo.</summary>
        public double EchoDelayS => _sig.Annotate.EchoDelayS;

        /// <summary>Sets the sanity state; extra stacks above the new cap are removed at once (Breakdown loses all).</summary>
        public void SetSanityState(SanityState state)
        {
            State = state;
            Clamp();
        }

        /// <summary>A spell Rite was cast: +gain stacks (to the cap), decay timer reset.</summary>
        public void OnSpellCast()
        {
            _sinceCast = 0;
            Stacks = Math.Min(MaxStacks, Stacks + (int)(_sig.GainPerSpellCast ?? 1));
            Refresh();
        }

        /// <summary>Advances decay, Annotate cooldown and the echo window.</summary>
        public void Tick(double dt)
        {
            if (dt <= 0) return;
            _annotateCooldown = Math.Max(0, _annotateCooldown - dt);
            if (_echoWindow > 0) _echoWindow = Math.Max(0, _echoWindow - dt);
            double interval = _sig.DecayIntervalS ?? 4.0;
            _sinceCast += dt;
            while (Stacks > 0 && _sinceCast >= interval)
            {
                _sinceCast -= interval;
                Stacks = Math.Max(0, Stacks - (int)(_sig.DecayAmount ?? 1));
            }
            if (Stacks == 0 && _sinceCast > interval) _sinceCast = interval;
            Clamp();
        }

        /// <summary>Sanity Annotate would cost now (2 per stack).</summary>
        public double AnnotateSanityCost => Stacks * _sig.Annotate.SanityCostPerStack;

        /// <summary>
        /// Annotate (class action): needs ≥ <c>min_stacks</c>, off cooldown and sanity above the cost. Consumes all
        /// stacks and arms the echo window. The caller pays <paramref name="sanityCost"/> through the sanity system.
        /// </summary>
        public AnnotateResult TryAnnotate(double currentSanity, out double sanityCost)
        {
            sanityCost = 0;
            ClassSignatureAnnotate a = _sig.Annotate;
            if (_annotateCooldown > 0) return AnnotateResult.OnCooldown;
            if (Stacks < a.MinStacks) return AnnotateResult.NotEnoughStacks;
            double cost = AnnotateSanityCost;
            if (currentSanity <= cost) return AnnotateResult.NotEnoughSanity;
            sanityCost = cost;
            EchoDamagePct = Math.Min(a.EchoDamageCapPct, a.EchoDamageBasePct + a.EchoDamagePerStackPct * Stacks);
            _echoWindow = a.WindowS;
            _annotateCooldown = a.CooldownS;
            Stacks = 0;
            Refresh();
            return AnnotateResult.Ok;
        }

        /// <summary>Consumes the armed echo for a spell being cast now. Returns false when none is armed.</summary>
        public bool TryConsumeEcho(out double damagePct, out double delayS)
        {
            damagePct = EchoDamagePct;
            delayS = _sig.Annotate.EchoDelayS;
            if (_echoWindow <= 0) return false;
            _echoWindow = 0;
            return true;
        }

        private void Clamp()
        {
            int max = MaxStacks;
            if (Stacks > max) Stacks = max;
            Refresh();
        }

        private void Refresh()
        {
            if (_appliedStacks == Stacks) return;
            _appliedStacks = Stacks;
            _stats.RemoveModifiersFromSource(ModifierSource);
            if (Stacks <= 0) return;
            foreach (StatMod m in _sig.PerStack)
                _stats.AddModifier(new StatModifier(m.Stat, ModifierKinds.Parse(m.Kind), m.Value * Stacks, ModifierSource));
        }
    }
}
