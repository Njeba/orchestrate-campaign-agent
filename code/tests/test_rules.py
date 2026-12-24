import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent import rules  # noqa: E402
from agent.metrics import meets, r2  # noqa: E402
from agent.comparisons import fmt_ms  # noqa: E402


class LimitReasonTests(unittest.TestCase):
    def test_current_limits_bind(self):
        for reason in ["Current signed spend clearance for this placement.",
                       "Placement approval for this variant and segment.",
                       "The creative names the other market's parlour.",
                       "Boston operations cleared up to $55 of additional spend for this placement and variant."]:
            self.assertEqual(rules.classify_limit(reason).kind, rules.LIMIT_BINDING, reason)

    def test_non_current_limits_are_ignored(self):
        for reason in ["Earlier provisional allocation limit.",
                       "Provisional clearance before the placement review.",
                       "Earlier provisional booking quote. The signed quote supersedes it.",
                       "Next allocation window after the current booking closes.",
                       "Next-cycle finance revision: contribution $11.45 before incentive. Not approved for the current booking.",
                       "Revised placement clearance after the next inventory check."]:
            self.assertEqual(rules.classify_limit(reason).kind, rules.LIMIT_NOT_CURRENT, reason)

    def test_indivisible_block(self):
        r = rules.classify_limit("Signed indivisible booking for the next flight: $131 total, one market and ad. "
                                 "No partial placement.")
        self.assertEqual(r.kind, rules.LIMIT_BLOCK)

    def test_finance_terms(self):
        r = rules.classify_limit("Signed account finance terms for this full $135 booking. Contribution is $9.20 "
                                 "per qualifying order, after merchandise and fulfillment costs and before the "
                                 "per-order incentive.")
        self.assertEqual(r.kind, rules.LIMIT_FINANCE)
        self.assertAlmostEqual(r.contribution_usd, 9.20)
        self.assertTrue(r.before_incentive)

    def test_empty_reason_defaults_to_binding(self):
        self.assertEqual(rules.classify_limit(None).kind, rules.LIMIT_BINDING)


class DefinitionTests(unittest.TestCase):
    def test_proxy_definitions(self):
        for d in ["Operational dashboard export. Rolling 14-day request submissions at refresh time.",
                  "Dashboard placeholder. The signed qualifying outcome report controls the decision.",
                  "Tracked starts of the next step in the peer exercise."]:
            self.assertEqual(rules.classify_definition(d), rules.DEF_PROXY, d)

    def test_qualifying_definitions(self):
        for d in [None, "Final unique qualifying outcomes after reconciliation.",
                  "Signed review replacing the cumulative snapshot. Exclusions include wrong SKU."]:
            self.assertEqual(rules.classify_definition(d), rules.DEF_QUALIFYING, d)

    def test_pending_review(self):
        self.assertEqual(rules.classify_definition("Qualification review still open for this cohort."),
                         rules.DEF_PENDING_REVIEW)


class QuestionParsingTests(unittest.TestCase):
    def test_per_arm_price(self):
        p = rules.test_terms(["The team can reserve an experiment at $25 of media for each arm."], 2026)
        self.assertEqual(p.per_arm_usd, 25.0)
        p = rules.test_terms(["calculate the shortfall against the $25-per-arm minimum."], 2026)
        self.assertEqual(p.per_arm_usd, 25.0)

    def test_fee(self):
        p = rules.test_terms(["Each arm costs $30 per arm plus a $15 one-time setup fee."], 2026)
        self.assertEqual((p.per_arm_usd, p.fees_usd), (30.0, 15.0))

    def test_no_price(self):
        self.assertFalse(rules.test_terms(["Propose a follow-up test of the opening."], 2026).found)

    def test_terms_from_limit_note(self):
        note = ("Signed placement clearance for the current rollout. The separate New York test slot is "
                "January 28. The agreed media floor is $22 for each arm and the experiment readout setup is $6 "
                "once. Each arm must book 15 distinct eligible recipients, with 34 available per arm in total and "
                "18 assigned per arm per day. Allow two days after delivery for fulfillment and eligibility "
                "reports.")
        t = rules.test_terms(["Approve the next bookings.", note], 2026)
        self.assertEqual((t.per_arm_usd, t.fees_usd, t.required_per_arm, t.available_per_arm,
                          t.assign_per_arm_per_day, t.review_days, t.start_date),
                         (22.0, 6.0, 15, 34, 18, 2, "2026-01-28"))

    def test_alternative_quotes_flagged(self):
        note = ("Standard costs $28 total, needs 24 assigned users per arm. Accelerated costs $22 total, "
                "needs 16 per arm. The slots are mutually exclusive.")
        self.assertTrue(rules.test_terms([note], 2026).has_alternatives)

    def test_per_ad_unit_values(self):
        q = "The signed contribution terms are $22 per qualifying unit for ad_09 and $25 for ad_11."
        self.assertEqual(rules.per_ad_unit_values(q), {"ad_09": 22.0, "ad_11": 25.0})

    def test_booking_mode(self):
        m = rules.booking_mode("Book at most one complete block at its signed amount. No partial blocks. "
                               "Round the projected count down to a whole outcome.")
        self.assertTrue(m.exclusive and m.floor_projection)
        self.assertFalse(rules.booking_mode("Split the $180 across both cities.").exclusive)


class NumericTests(unittest.TestCase):
    def test_meets_boundaries(self):
        self.assertTrue(meets(94.0, ">=", 94))      # exactly at the floor passes
        self.assertTrue(meets(10.0, "<=", 10))      # exactly at the ceiling passes
        self.assertFalse(meets(10.01, "<=", 10))
        self.assertIsNone(meets(None, "<=", 10))
        with self.assertRaises(ValueError):
            meets(1.0, "<", 2)

    def test_round(self):
        self.assertEqual(r2(3.335), 3.34)    # tie, odd cent rounds up to even
        self.assertEqual(r2(5.125), 5.12)    # tie, even cent stays (case_02 in sample_output.csv)
        self.assertEqual(r2(4.625), 4.62)    # case_11
        self.assertEqual(r2(2.675), 2.68)    # float 2.67499.. still treated as the decimal tie 2.675
        self.assertEqual(r2(-1.005), -1.0)
        self.assertEqual(r2(1.006), 1.01)
        self.assertIsNone(r2(None))

    def test_fmt_ms(self):
        self.assertEqual(fmt_ms(3000), "00:03")
        self.assertEqual(fmt_ms(7800), "00:07.8")
        self.assertEqual(fmt_ms(65000), "01:05")


if __name__ == "__main__":
    unittest.main()
