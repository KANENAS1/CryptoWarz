"""Word you go out and get, and why accuracy was the wrong lever.

The platform gave other players exactly one use - a coat to go through - and a
system whose only verb is violence is a thin system. Somebody standing at your
stop is now worth two entirely different things, and you get one of them.
"""

import random
import statistics
import unittest

from cryptowarz.game import (ASK_MAX, ASK_MIN, ASK_SHARE, LEAK_ACCURACY,
                             TIP_ACCURACY, TIP_FRESH_FOR, TOUT_ACCURACY,
                             TOUT_DISCOUNT, Game)


def warmed(seed, days=6):
    game = Game(seed=seed)
    for _ in range(days):
        game.state.drift(game.rng)
    return game


class TestKnowingTheRightThingBeatsBeingRight(unittest.TestCase):
    """The finding this feature turns on.

    Gossip picks the loudest coin. That sounds like good information and
    measurably is not: the loudest coin has travelled furthest from its middle,
    so the pull back is about to eat the run. Told right 95% of the time, that
    tip still only lands 56% - barely better than the tout's 52%.

    Raising accuracy does almost nothing. Asking the better question - what is
    moving hardest WITH ROOM LEFT - takes the same tip to 69%.
    """

    def felt(self, accuracy, shrewd, n=900, horizon=3):
        hits = total = 0
        for i in range(n):
            game = Game(seed=i)
            for _ in range(random.Random(i).randint(2, 12)):
                game.state.drift(game.rng)
            found = game._worth_gossiping_about(shrewd=shrewd)
            if not found:
                continue
            symbol, trend = found
            before = game.state.levels[symbol]
            up = game._write_tip(symbol, trend, accuracy, "test")
            for _ in range(horizon):
                game.state.drift(game.rng)
            after = game.state.levels[symbol]
            hits += (after > before) if up else (after < before)
            total += 1
        return hits / max(1, total)

    def test_a_leak_is_worth_more_than_a_tout(self):
        tout = self.felt(TOUT_ACCURACY, shrewd=False)
        leak = self.felt(LEAK_ACCURACY, shrewd=True)
        self.assertGreater(leak, tout + 0.08,
                           f"a leak lands {leak:.0%} against a tout's {tout:.0%} - "
                           f"not worth paying more for")

    def test_the_lever_is_the_question_not_the_accuracy(self):
        """Told right 95% of the time but asked the loud question, a tip is
        barely better than one told right 70% of the time. This is the test
        that stops somebody 'improving' the leak by raising a number."""
        loud_but_honest = self.felt(LEAK_ACCURACY, shrewd=False)
        shrewd = self.felt(LEAK_ACCURACY, shrewd=True)
        self.assertGreater(shrewd, loud_but_honest + 0.08,
                           "asking the better question bought nothing")

    def test_a_leak_is_still_wrong_often_enough_to_be_a_decision(self):
        """A tip you can bank is not information, it is an instruction."""
        leak = self.felt(LEAK_ACCURACY, shrewd=True)
        self.assertLess(leak, 0.85, f"a leak lands {leak:.0%} - that is an oracle")
        self.assertGreater(leak, 0.6, f"a leak lands {leak:.0%} - that is a coin flip")


class TestWhatAskingCosts(unittest.TestCase):
    def test_the_price_scales_with_the_run(self):
        """Flat prices stop mattering by day twenty."""
        poor, rich = warmed(1), warmed(2)
        poor.player.cash = 5_000.0
        rich.player.cash = 80_000.0
        self.assertLess(poor.ask_price(), rich.ask_price())

    def test_and_is_bounded_at_both_ends(self):
        game = warmed(3)
        game.player.cash = 0.0
        self.assertEqual(game.ask_price(), ASK_MIN)
        game.player.cash = 10_000_000.0
        self.assertEqual(game.ask_price(), ASK_MAX)

    def test_the_tout_charges_less(self):
        game = warmed(4)
        game.player.cash = 50_000.0
        self.assertAlmostEqual(game.ask_price(tout=True),
                               game.ask_price() * TOUT_DISCOUNT)

    def test_you_cannot_buy_what_you_cannot_afford(self):
        game = warmed(5)
        game.player.cash = 1.0
        with self.assertRaises(ValueError):
            game.ask_around()

    def test_asking_takes_the_money_and_leaves_a_tip(self):
        game = warmed(6)
        game.player.cash = 40_000.0
        before = game.player.cash
        try:
            game.ask_around()
        except ValueError:
            self.skipTest("nothing running in this market")
        self.assertLess(game.player.cash, before)
        self.assertIsNotNone(game.tip)
        self.assertEqual(game.tip["from"], "the platform")

    def test_a_refused_ask_costs_nothing(self):
        """Paying for silence would be the worst bug this could have."""
        game = warmed(7)
        game.player.cash = 40_000.0
        game.state.trends = {sym: 0.0 for sym in game.state.trends}
        game.state.levels = {c.symbol: c.mid for c in __import__(
            "cryptowarz.coins", fromlist=["COINS"]).COINS}
        before = game.player.cash
        with self.assertRaises(ValueError):
            game.ask_around()
        self.assertEqual(game.player.cash, before)

    def test_you_cannot_ask_with_somebody_in_front_of_you(self):
        game = warmed(8)
        game.player.cash = 40_000.0
        game.pending = {"kind": "stickup", "day": 1, "line": "x", "station": "y"}
        with self.assertRaises(ValueError):
            game.ask_around()


class TestTheTipItLeaves(unittest.TestCase):
    def test_it_says_who_told_you(self):
        game = warmed(9)
        game.player.cash = 40_000.0
        try:
            game.ask_around(tout=True)
        except ValueError:
            self.skipTest("nothing running")
        self.assertEqual(game.tip["from"], "a tout")

    def test_it_goes_stale_like_any_other_word(self):
        game = warmed(10)
        game.player.cash = 40_000.0
        try:
            game.ask_around()
        except ValueError:
            self.skipTest("nothing running")
        self.assertIsNotNone(game.tip)
        game.day += TIP_FRESH_FOR + 1
        self.assertIsNone(game.tip)

    def test_the_dice_man_is_unchanged(self):
        """He asks the loud question, as he always did - the refactor that
        added leaks must not have quietly upgraded him."""
        self.assertLess(TIP_ACCURACY, LEAK_ACCURACY)
        self.assertGreater(TIP_ACCURACY, TOUT_ACCURACY)


if __name__ == "__main__":
    unittest.main()


class TestAWordIsGoodTodayAndTodayOnly(unittest.TestCase):
    """The most expensive constant in the game, measured at last.

    TIP_FRESH_FOR was 3, and following whispers at that setting ran 37% solvent
    against 53% for ignoring them entirely. Sixteen points WORSE than paying no
    attention. The direction was never wrong - a tip is right about tomorrow
    and silent about the day after - so three days meant three days of buying a
    coin whose run was over. What decayed was the usefulness, and the accuracy
    measurement that everyone had been quoting could not see it.
    """

    def test_a_whisper_dies_the_next_day(self):
        game = warmed(21)
        game.player.cash = 40_000.0
        try:
            game.ask_around()
        except ValueError:
            self.skipTest("nothing running")
        self.assertIsNotNone(game.tip, "the word was not even good today")
        game.day += 1
        self.assertIsNone(game.tip, "a day-old whisper is still being offered")

    def test_the_window_is_the_one_that_was_measured(self):
        """A guard on a number, because the number is the feature. Changing it
        is allowed; changing it by accident is not."""
        from cryptowarz.game import TIP_FRESH_FOR

        self.assertEqual(TIP_FRESH_FOR, 0,
                         "a whisper kept past the day it arrives measured WORSE "
                         "than ignoring whispers altogether")


class TestWhatYouPayForPointsUp(unittest.TestCase):
    """You asked what to buy. A tout naming something falling over is an
    answer to a question nobody asked, and 41% of paid words used to be one."""

    def test_a_paid_word_never_names_something_falling(self):
        found_any = False
        for seed in range(40):
            game = warmed(seed, days=8)
            for shrewd in (False, True):
                found = game._worth_buying_word_on(shrewd=shrewd)
                if found is not None:
                    found_any = True
                    self.assertGreater(found[1], 0, f"seed {seed}: paid word points down")
        self.assertTrue(found_any, "no market in forty had anything to say")

    def test_nobody_charges_you_for_having_nothing_to_say(self):
        from cryptowarz.coins import COINS

        game = warmed(31)
        game.player.cash = 40_000.0
        for coin in COINS:                       # a market going nowhere
            game.state.trends[coin.symbol] = 0.0
            game.state.levels[coin.symbol] = coin.mid
        before = game.player.cash
        with self.assertRaises(ValueError):
            game.ask_around()
        self.assertEqual(game.player.cash, before)

    def test_free_gossip_may_still_be_about_anything(self):
        """The dice man is not selling you anything, so he is allowed to tell
        you a coin is falling over. The ranking only has to hold where money
        changes hands."""
        from cryptowarz.game import Game

        game = Game(seed=3)
        self.assertTrue(hasattr(game, "_worth_gossiping_about"))


class TestAskingDoesNotMoveTheMarket(unittest.TestCase):
    """Whether somebody lies to you is a hash, not a draw from the market.

    It used to come off the run's own stream, so merely ASKING changed what the
    prices then did. Strange on its face, and quietly ruinous to measurement:
    two bots differing only in whether they ask were not playing the same
    market from the first question onwards, which invalidated every comparison
    anybody made of a tip-reading strategy.
    """

    def test_the_prices_are_where_they_would_have_been(self):
        asked = never = None
        for seed in (9, 12, 21, 33):
            game = warmed(seed, days=8)
            game.player.cash = 40_000.0
            before = dict(game.state.levels)
            state = game.rng.getstate()
            try:
                game.ask_around()
            except ValueError:
                continue
            asked = dict(game.state.levels)
            never = before
            self.assertEqual(asked, never, f"seed {seed}: asking moved the prices")
            self.assertEqual(game.rng.getstate(), state,
                             f"seed {seed}: asking spent the market's dice")
        self.assertIsNotNone(asked, "no market in four had anything to say")

    def test_the_same_run_is_lied_to_the_same_way(self):
        """Deterministic, so it cannot be rerolled by reloading."""
        first = warmed(44, days=8)
        second = warmed(44, days=8)
        first.player.cash = second.player.cash = 40_000.0
        try:
            a = first.ask_around()
            b = second.ask_around()
        except ValueError:
            self.skipTest("nothing running")
        self.assertEqual(a, b)
        self.assertEqual(first.tip, second.tip)


class TestAToutIsImpreciseNotWrong(unittest.TestCase):
    """The trap playing the game turned up.

    The tout named the biggest RISER, which in a mean-reverting market is the
    coin most about to revert. Following touts ran 30% solvent against 52% for
    ignoring every word - not a weak tip, a reliably bad one. And the terminal
    has no platform, so the tout was the only word a terminal player could buy.

    Both sources ask the same question now. What a tout lacks is precision: he
    names one of the best few, and somebody riding the line names the best one.
    """

    def test_both_sources_ask_the_same_question(self):
        """A cheap source may be vaguer. It may not point the wrong way."""
        from cryptowarz.game import TOUT_SPREAD

        for seed in range(60):
            game = warmed(seed, days=9)
            shrewd = game._worth_buying_word_on(shrewd=True)
            rough = game._worth_buying_word_on(shrewd=False)
            if shrewd is None:
                self.assertIsNone(rough, f"seed {seed}")
                continue
            self.assertIsNotNone(rough, f"seed {seed}")
            self.assertGreater(rough[1], 0, f"seed {seed}: the tout points down")

    def test_a_tout_names_one_of_the_best_few(self):
        from cryptowarz.coins import COINS
        from cryptowarz.game import TOUT_SPREAD

        for seed in range(60):
            game = warmed(seed, days=9)
            rough = game._worth_buying_word_on(shrewd=False)
            if rough is None:
                continue
            scored = []
            for coin in COINS:
                if coin.symbol == "USDC":
                    continue
                level = game.state.levels[coin.symbol]
                import math
                pull = coin.pull * math.log(coin.mid / level) if level > 0 else 0.0
                value = game.state.running(coin.symbol) + pull
                if value >= coin.vol * 0.5:
                    scored.append((coin.symbol, value))
            scored.sort(key=lambda pair: -pair[1])
            best = [sym for sym, _ in scored[:TOUT_SPREAD]]
            self.assertIn(rough[0], best, f"seed {seed}: tout named outside the best few")

    def test_the_leak_names_the_best_one(self):
        for seed in range(40):
            game = warmed(seed, days=9)
            shrewd = game._worth_buying_word_on(shrewd=True)
            if shrewd is None:
                continue
            rough_values = [game._worth_buying_word_on(shrewd=False)[1]]
            self.assertGreaterEqual(shrewd[1], max(rough_values),
                                    f"seed {seed}: the leak is not the better word")

    def test_which_one_the_tout_names_cannot_be_rerolled(self):
        a, b = warmed(77, days=9), warmed(77, days=9)
        self.assertEqual(a._worth_buying_word_on(shrewd=False),
                         b._worth_buying_word_on(shrewd=False))

    def test_a_tout_costs_a_fraction_of_a_leak(self):
        from cryptowarz.game import TOUT_DISCOUNT

        game = warmed(5)
        game.player.cash = 60_000.0
        self.assertAlmostEqual(game.ask_price(tout=True),
                               game.ask_price() * TOUT_DISCOUNT)
        self.assertLess(TOUT_DISCOUNT, 0.5, "a wash should not cost most of an edge")
