using System;
using System.Collections.Generic;
using DrownedStar.Core.Entities;
using DrownedStar.Core.Events;
using DrownedStar.Core.Quests;
using Xunit;

namespace DrownedStar.Core.Tests
{
    public class EventBusTests
    {
        [Fact]
        public void PublishesToTypedSubscribersInOrder()
        {
            var bus = new EventBus();
            var log = new List<string>();
            bus.Subscribe<OnLevelUp>(e => log.Add("a" + e.NewLevel));
            bus.Subscribe<OnLevelUp>(e => log.Add("b" + e.NewLevel));
            bus.Subscribe<OnBreakdownStarted>(e => log.Add("wrong"));
            bus.Publish(new OnLevelUp(null, 1, 2, 1));
            Assert.Equal(new[] { "a2", "b2" }, log);
        }

        [Fact]
        public void DisposeUnsubscribes()
        {
            var bus = new EventBus();
            int n = 0;
            IDisposable token = bus.Subscribe<OnBreakdownEnded>(_ => n++);
            bus.Publish(new OnBreakdownEnded(null));
            token.Dispose();
            token.Dispose();
            bus.Publish(new OnBreakdownEnded(null));
            Assert.Equal(1, n);
            Assert.Equal(0, bus.HandlerCount<OnBreakdownEnded>());
        }

        [Fact]
        public void ReentrantSubscribeAndPublishAreSafe()
        {
            var bus = new EventBus();
            var log = new List<string>();
            bus.Subscribe<OnQuestUpdated>(e =>
            {
                log.Add("q:" + e.QuestId);
                bus.Subscribe<OnQuestUpdated>(_ => log.Add("late"));
                if (e.QuestId == "quest_a") bus.Publish(new OnQuestUpdated("quest_b", QuestState.Active, QuestState.Ready));
            });
            bus.Publish(new OnQuestUpdated("quest_a", QuestState.NotStarted, QuestState.Active));
            Assert.Equal(new[] { "q:quest_a", "q:quest_b" }, log.GetRange(0, 2));
        }

        [Fact]
        public void ThrowingHandlerDoesNotStopOthers()
        {
            var bus = new EventBus();
            int ran = 0;
            bus.Subscribe<OnSanityThresholdChanged>(_ => throw new InvalidOperationException("boom"));
            bus.Subscribe<OnSanityThresholdChanged>(_ => ran++);
            var ex = Assert.Throws<InvalidOperationException>(() =>
                bus.Publish(new OnSanityThresholdChanged(null, SanityState.Lucid, SanityState.Unsettled, 70)));
            Assert.Equal("boom", ex.Message);
            Assert.Equal(1, ran);
        }
    }
}
