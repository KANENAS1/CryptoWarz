"""The guards in scripts/balance.py have to fail on the real thing.

A guard nobody has watched fail is decoration. These reintroduce regressions
the ladder guard exists for and insist it complains - including one that only
appears on the hard tiers, which the first version of that guard could not see
at all, because it summed the tiers together before checking anything.
"""

import contextlib
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import balance as B                                           # noqa: E402
from cryptowarz import progress as P                          # noqa: E402

#: Small on purpose. These tests are about whether the guard FIRES, not about
#: the ladder's true shape - balance.py measures that, with enough runs to see
#: a 1% grade. Mixing the two jobs is how the guard came to be under-powered.
RUNS = 120


class LadderGuard(unittest.TestCase):
    def setUp(self):
        self._runs, B.GRADE_RUNS = B.GRADE_RUNS, RUNS
        self._grade = P.run_grade
        self.addCleanup(self._restore)

    def _restore(self):
        B.GRADE_RUNS = self._runs
        P.run_grade = self._grade

    def complaints(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return B.grade_table()

    def test_it_catches_the_two_failures_being_merged_again(self):
        """E and F describe different runs. Collapsing them is the regression
        this guard mainly exists for."""
        real = self._grade
        P.run_grade = lambda g: "F" if real(g) in ("E", "F") else real(g)
        said = self.complaints()
        self.assertTrue(said, "merging E into F raised no complaint")
        self.assertTrue(any("E" in w for w in said), said)

    def test_it_catches_a_grade_dead_on_the_HARD_TIERS_ONLY(self):
        """The one the old guard could not see.

        It summed every tier before checking, so a grade unreachable at tiers
        3-5 hid behind tier 1 earning it. The complaint must name the tiers.
        """
        real = self._grade

        def no_C_when_hard(game):
            letter = real(game)
            return "B" if letter == "C" and getattr(game, "tier", 1) >= 3 else letter

        P.run_grade = no_C_when_hard
        said = self.complaints()
        self.assertTrue(said, "a grade dead on the hard tiers raised no complaint")
        named = {w.split()[1] for w in said if w.startswith("tier ")}
        self.assertTrue({"3", "4", "5"} <= named,
                        f"complained about {sorted(named)}, not the hard tiers")
        self.assertNotIn("1", named, "tier 1 still earns C and was blamed anyway")

    def test_it_catches_the_ladder_flattened_to_pass_or_fail(self):
        real = self._grade
        P.run_grade = lambda g: "S+" if real(g) in ("S+", "S", "A") else "F"
        self.assertTrue(self.complaints(), "a two-letter ladder raised no complaint")

    def test_the_thresholds_are_in_the_order_they_have_to_be(self):
        """Reachable must be below live, or a grade could be live and
        unreachable at the same time."""
        self.assertLess(B.REACHABLE_SHARE, B.LIVE_SHARE)
        self.assertGreater(B.COLLAPSE_SHARE, 0.5)
        self.assertLessEqual(B.MIN_LIVE_GRADES, len(P.GRADES) + 1)

    def test_it_runs_enough_to_see_a_rare_grade(self):
        """At 250 runs a grade genuinely worth 1% read as 0%, and the guard
        reported a collapse that was not there. An under-powered guard does not
        just miss regressions, it invents them."""
        self.assertGreaterEqual(
            B.GRADE_RUNS if B.GRADE_RUNS != RUNS else self._runs, 600,
            "too few runs per tier to tell 1% from 0%")


if __name__ == "__main__":
    unittest.main()
