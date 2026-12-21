using System;
using System.Collections.Generic;
using System.Runtime.ExceptionServices;

namespace DrownedStar.Core.Events
{
    /// <summary>Marker for event payloads published on an <see cref="IEventBus"/>. Prefer <c>readonly struct</c>s.</summary>
    public interface IGameEvent { }

    /// <summary>
    /// Synchronous, typed publish/subscribe. Systems talk through events instead of referencing each other
    /// (e.g. the DamagePipeline publishes <see cref="OnEntityKilled"/>; Progression, Loot, Quests and UI react).
    /// </summary>
    public interface IEventBus
    {
        /// <summary>Registers a handler. Dispose the returned token to unsubscribe.</summary>
        IDisposable Subscribe<T>(Action<T> handler) where T : IGameEvent;

        /// <summary>Removes a handler (same delegate instance as subscribed). No-op if absent.</summary>
        void Unsubscribe<T>(Action<T> handler) where T : IGameEvent;

        /// <summary>
        /// Calls every handler of <typeparamref name="T"/> now, in subscription order. Handlers may publish,
        /// subscribe or unsubscribe re-entrantly; changes apply from the next publish. If handlers throw, the
        /// rest still run and the exception(s) are rethrown afterwards.
        /// </summary>
        void Publish<T>(T evt) where T : IGameEvent;
    }

    /// <summary>Default <see cref="IEventBus"/>. Not thread-safe (main thread only), allocation-free per publish.</summary>
    public sealed class EventBus : IEventBus
    {
        private readonly Dictionary<Type, object> _handlers = new Dictionary<Type, object>();

        private sealed class HandlerList<T>
        {
            // Copy-on-write so publishing never sees a list mutated mid-iteration.
            public Action<T>[] Items = new Action<T>[0];
        }

        private sealed class Subscription<T> : IDisposable where T : IGameEvent
        {
            private EventBus _bus;
            private readonly Action<T> _handler;

            public Subscription(EventBus bus, Action<T> handler) { _bus = bus; _handler = handler; }

            public void Dispose()
            {
                _bus?.Unsubscribe(_handler);
                _bus = null;
            }
        }

        private HandlerList<T> ListFor<T>(bool create)
        {
            if (_handlers.TryGetValue(typeof(T), out object o)) return (HandlerList<T>)o;
            if (!create) return null;
            var list = new HandlerList<T>();
            _handlers[typeof(T)] = list;
            return list;
        }

        /// <inheritdoc/>
        public IDisposable Subscribe<T>(Action<T> handler) where T : IGameEvent
        {
            if (handler == null) throw new ArgumentNullException(nameof(handler));
            HandlerList<T> list = ListFor<T>(true);
            var copy = new Action<T>[list.Items.Length + 1];
            Array.Copy(list.Items, copy, list.Items.Length);
            copy[copy.Length - 1] = handler;
            list.Items = copy;
            return new Subscription<T>(this, handler);
        }

        /// <inheritdoc/>
        public void Unsubscribe<T>(Action<T> handler) where T : IGameEvent
        {
            HandlerList<T> list = ListFor<T>(false);
            if (list == null) return;
            int i = Array.IndexOf(list.Items, handler);
            if (i < 0) return;
            var copy = new Action<T>[list.Items.Length - 1];
            Array.Copy(list.Items, 0, copy, 0, i);
            Array.Copy(list.Items, i + 1, copy, i, list.Items.Length - i - 1);
            list.Items = copy;
        }

        /// <inheritdoc/>
        public void Publish<T>(T evt) where T : IGameEvent
        {
            HandlerList<T> list = ListFor<T>(false);
            if (list == null) return;
            Action<T>[] items = list.Items;
            List<Exception> errors = null;
            for (int i = 0; i < items.Length; i++)
            {
                try { items[i](evt); }
                catch (Exception e) { (errors ??= new List<Exception>()).Add(e); }
            }
            if (errors == null) return;
            if (errors.Count == 1) ExceptionDispatchInfo.Capture(errors[0]).Throw();
            throw new AggregateException("Event handlers for " + typeof(T).Name + " threw", errors);
        }

        /// <summary>Number of handlers for an event type (diagnostics and tests).</summary>
        public int HandlerCount<T>() where T : IGameEvent => ListFor<T>(false)?.Items.Length ?? 0;
    }
}
