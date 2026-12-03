"""Comparative Ranking Oracle — aggregation, validator, and e2e tests.

Covers the mechanism that distinguishes this contract: pairwise matrix
aggregation (Copeland primary, Bradley-Terry + win-margin tie-breaks),
Condorcet cycle detection, contested top ties, Kendall-tau validator
equivalence (same top item + bounded tau distance), aggregation-honesty
checks (a leader whose order is not reproducible from its matrix is
rejected before any validator prompt runs), and full rank_round() runs
that store on agreement and store nothing on disagreement.

Run from the repository root: python -m unittest -v tests.test_ranking_oracle
"""

import json
import os
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
_TESTS = os.path.dirname(os.path.abspath(__file__))
if _TESTS not in sys.path:
    sys.path.insert(0, _TESTS)

import genlayer_stub

stub = genlayer_stub.install()

from contracts.ranking_contract import (
    ComparativeRankingOracle,
    _aggregate,
    _check_matrix,
    _kendall_tau_distance,
    _orders_agree,
    _pairs,
    _tau_tolerance,
    _validator_fn,
)

CRITERION = "expected impact per dollar over 12 months"
ITEMS = [
    {"title": "Alpha", "text": "Alpha proposal text."},
    {"title": "Beta", "text": "Beta proposal text."},
    {"title": "Gamma", "text": "Gamma proposal text."},
    {"title": "Delta", "text": "Delta proposal text."},
]
ITEMS_JSON = json.dumps(ITEMS)


def _entry(i, j, winner, margin=2):
    return {"i": i, "j": j, "winner": winner, "margin": margin, "reason": "r"}


def _matrix_from_winners(winners, n=4, margin=2):
    """winners: dict (i,j) -> winner index or -1. Returns full matrix."""
    return [_entry(i, j, winners[(i, j)], 0 if winners[(i, j)] == -1 else margin)
            for (i, j) in _pairs(n)]


# Strict total order 0 > 1 > 2 > 3.
STRICT = {(0, 1): 0, (0, 2): 0, (0, 3): 0, (1, 2): 1, (1, 3): 1, (2, 3): 2}
# Cycle at the top: 0>1, 1>2, 2>0; all beat 3.
CYCLE = {(0, 1): 0, (0, 2): 2, (0, 3): 0, (1, 2): 1, (1, 3): 1, (2, 3): 2}


def _llm_for_matrix(winners, n=4, margin=2):
    """Scripted exec_prompt responses reproducing a winners dict."""
    responses = []
    for (i, j) in _pairs(n):
        w = winners[(i, j)]
        if w == -1:
            responses.append({"winner": "tie", "margin": 0, "reason": "even"})
        elif w == i:
            responses.append({"winner": "A", "margin": margin, "reason": "A stronger"})
        else:
            responses.append({"winner": "B", "margin": margin, "reason": "B stronger"})
    return responses


def _leader_result(winners, n=4, margin=2):
    matrix = _matrix_from_winners(winners, n=n, margin=margin)
    agg = _aggregate(matrix, n)
    return {
        "matrix": matrix,
        "order": agg["order"],
        "scores": agg["scores"],
        "status": agg["status"],
        "contested_reason": agg["contested_reason"],
        "contested_group": agg["contested_group"],
        "top_margin": agg["top_margin"],
        "cycles": agg["cycles"],
    }


class TestAggregation(unittest.TestCase):
    def test_strict_order_copeland(self):
        agg = _aggregate(_matrix_from_winners(STRICT), 4)
        self.assertEqual(agg["order"], [0, 1, 2, 3])
        self.assertEqual([s["copeland"] for s in agg["scores"]], [3, 1, -1, -3])
        self.assertEqual(agg["status"], "finalized")
        self.assertEqual(agg["top_margin"], 2)
        self.assertEqual(agg["cycles"], [])

    def test_bradley_terry_monotone_with_order(self):
        agg = _aggregate(_matrix_from_winners(STRICT), 4)
        bt = [s["bradley_terry_micro"] for s in agg["scores"]]
        self.assertTrue(bt[0] > bt[1] > bt[2] > bt[3])

    def test_tie_counts_neither_win_nor_loss(self):
        winners = dict(STRICT)
        winners[(2, 3)] = -1
        agg = _aggregate(_matrix_from_winners(winners), 4)
        self.assertEqual(agg["scores"][2]["ties"], 1)
        self.assertEqual(agg["scores"][2]["copeland"], -2)
        self.assertEqual(agg["scores"][3]["copeland"], -2)

    def test_copeland_three_way_tie_cycle_contested(self):
        # 0 and 1 both finish 2-1 on Copeland (0>1 head-to-head, but
        # 2 beats 0 and loses to 1; 3 loses to both... construct:
        # 0>1, 2>0, 0>3, 1>2, 1>3, 2>3 => copeland 0:1,1:1,2:1,3:-3
        # Margins: make 1's wins decisive, 0's slight.
        matrix = [
            _entry(0, 1, 0, 1), _entry(0, 2, 2, 1), _entry(0, 3, 0, 1),
            _entry(1, 2, 1, 3), _entry(1, 3, 1, 3), _entry(2, 3, 2, 1),
        ]
        agg = _aggregate(matrix, 4)
        self.assertEqual([s["copeland"] for s in agg["scores"]], [1, 1, 1, -3])
        # 0,1,2 form a cycle (0>1>2>0) containing the top -> contested.
        self.assertEqual(agg["status"], "contested")
        self.assertEqual(agg["contested_reason"], "top_cycle")
        self.assertEqual(agg["contested_group"], [0, 1, 2])
        # Order still total and deterministic.
        self.assertEqual(sorted(agg["order"]), [0, 1, 2, 3])

    def test_top_cycle_contested(self):
        agg = _aggregate(_matrix_from_winners(CYCLE), 4)
        self.assertEqual(agg["status"], "contested")
        self.assertEqual(agg["contested_reason"], "top_cycle")
        self.assertEqual(agg["contested_group"], [0, 1, 2])
        self.assertIn([0, 1, 2], agg["cycles"])

    def test_cycle_below_top_still_finalized(self):
        # 0 beats everyone; 1>2, 2>3, 3>1 cycle for places 2-4.
        winners = {(0, 1): 0, (0, 2): 0, (0, 3): 0,
                   (1, 2): 1, (1, 3): 3, (2, 3): 2}
        agg = _aggregate(_matrix_from_winners(winners), 4)
        self.assertEqual(agg["order"][0], 0)
        self.assertEqual(agg["status"], "finalized")
        self.assertIn([1, 2, 3], agg["cycles"])

    def test_top_tie_contested(self):
        # n=3: 0 ties 1; both beat 2 with equal margins.
        matrix = [_entry(0, 1, -1, 0), _entry(0, 2, 0, 2), _entry(1, 2, 1, 2)]
        agg = _aggregate(matrix, 3)
        self.assertEqual(agg["status"], "contested")
        self.assertEqual(agg["contested_reason"], "top_tie")
        self.assertEqual(agg["contested_group"], [0, 1])
        self.assertEqual(agg["top_margin"], 0)

    def test_top_tie_separated_by_margin_finalized(self):
        # 0 ties 1 head-to-head but beats 2 decisively while 1 barely
        # beats 2: Bradley-Terry separates them -> finalized.
        matrix = [_entry(0, 1, -1, 0), _entry(0, 2, 0, 3), _entry(1, 2, 1, 1)]
        agg = _aggregate(matrix, 3)
        self.assertEqual(agg["order"][0], 0)
        self.assertEqual(agg["status"], "finalized")

    def test_aggregation_deterministic(self):
        m = _matrix_from_winners(CYCLE)
        self.assertEqual(_aggregate(m, 4), _aggregate(m, 4))

    def test_matrix_validation(self):
        with self.assertRaises(stub.vm.UserError):
            _check_matrix([_entry(0, 1, 0)], 4)  # missing pairs
        bad = _matrix_from_winners(STRICT)
        bad[0] = _entry(0, 1, 3)  # winner not in pair
        with self.assertRaises(stub.vm.UserError):
            _check_matrix(bad, 4)
        bad2 = _matrix_from_winners(STRICT)
        bad2[0] = _entry(0, 1, -1, 2)  # tie with margin
        with self.assertRaises(stub.vm.UserError):
            _check_matrix(bad2, 4)


class TestKendallTau(unittest.TestCase):
    def test_identical_orders_zero(self):
        self.assertEqual(_kendall_tau_distance([0, 1, 2, 3], [0, 1, 2, 3]), 0)

    def test_adjacent_swap_one(self):
        self.assertEqual(_kendall_tau_distance([0, 1, 2, 3], [0, 2, 1, 3]), 1)

    def test_reversed_order_max(self):
        self.assertEqual(_kendall_tau_distance([0, 1, 2, 3], [3, 2, 1, 0]), 6)

    def test_tolerance_scales(self):
        self.assertEqual(_tau_tolerance(3), 2)
        self.assertEqual(_tau_tolerance(4), 2)
        self.assertEqual(_tau_tolerance(8), 9)


class TestOrdersAgree(unittest.TestCase):
    def _agg(self, order, status="finalized", reason="none", group=None):
        return {"order": order, "status": status,
                "contested_reason": reason, "contested_group": group or []}

    def test_same_order_agrees(self):
        self.assertTrue(_orders_agree(self._agg([0, 1, 2, 3]),
                                       self._agg([0, 1, 2, 3]), 4))

    def test_middle_swap_within_tolerance_agrees(self):
        self.assertTrue(_orders_agree(self._agg([0, 1, 2, 3]),
                                       self._agg([0, 2, 1, 3]), 4))

    def test_different_top_disagrees(self):
        self.assertFalse(_orders_agree(self._agg([0, 1, 2, 3]),
                                        self._agg([1, 0, 2, 3]), 4))

    def test_beyond_tolerance_disagrees(self):
        self.assertFalse(_orders_agree(self._agg([0, 1, 2, 3]),
                                        self._agg([0, 3, 2, 1]), 4))

    def test_finalized_vs_contested_disagrees(self):
        self.assertFalse(_orders_agree(
            self._agg([0, 1, 2, 3]),
            self._agg([0, 1, 2, 3], "contested", "top_cycle", [0, 1, 2]), 4))

    def test_contested_same_group_agrees(self):
        a = self._agg([0, 1, 2, 3], "contested", "top_cycle", [0, 1, 2])
        b = self._agg([1, 0, 2, 3], "contested", "top_cycle", [0, 1, 2])
        self.assertTrue(_orders_agree(a, b, 4))

    def test_contested_different_group_disagrees(self):
        a = self._agg([0, 1, 2, 3], "contested", "top_cycle", [0, 1, 2])
        b = self._agg([0, 1, 2, 3], "contested", "top_tie", [0, 1])
        self.assertFalse(_orders_agree(a, b, 4))


class TestValidator(unittest.TestCase):
    def setUp(self):
        stub.reset()

    def _validate(self, leader, validator_winners):
        stub.queue_responses(_llm_for_matrix(validator_winners))
        return _validator_fn(stub.vm.Return(leader), CRITERION, ITEMS)

    def test_agreement_passes(self):
        self.assertTrue(self._validate(_leader_result(STRICT), STRICT))

    def test_middle_disagreement_within_tolerance_passes(self):
        # Validator swaps 2/3 only (2 beats 3 becomes 3 beats 2):
        # order 0,1,3,2 -> tau distance 1, same top.
        winners = dict(STRICT)
        winners[(2, 3)] = 3
        self.assertTrue(self._validate(_leader_result(STRICT), winners))

    def test_different_top_fails(self):
        winners = dict(STRICT)
        winners[(0, 1)] = 1
        winners[(1, 2)] = 1
        winners[(0, 2)] = 0
        # Validator order: 1 top (1 beats 0,2,3). Leader top is 0.
        self.assertFalse(self._validate(_leader_result(STRICT), winners))

    def test_dishonest_aggregation_rejected_without_prompts(self):
        leader = _leader_result(STRICT)
        leader["order"] = [3, 2, 1, 0]  # not reproducible from matrix
        stub.queue_responses(_llm_for_matrix(STRICT))
        self.assertFalse(
            _validator_fn(stub.vm.Return(leader), CRITERION, ITEMS))
        self.assertEqual(stub.PROMPTS, [])  # rejected before any prompt

    def test_faked_status_rejected(self):
        leader = _leader_result(CYCLE)
        leader["status"] = "finalized"
        leader["contested_reason"] = "none"
        leader["contested_group"] = []
        self.assertFalse(self._validate(leader, CYCLE))

    def test_contested_agreement_passes(self):
        self.assertTrue(self._validate(_leader_result(CYCLE), CYCLE))

    def test_contested_vs_finalized_fails(self):
        self.assertFalse(self._validate(_leader_result(CYCLE), STRICT))

    def test_broken_validator_output_fails(self):
        leader = _leader_result(STRICT)
        stub.queue_responses(["not json {{{"] + _llm_for_matrix(STRICT)[1:])
        self.assertFalse(
            _validator_fn(stub.vm.Return(leader), CRITERION, ITEMS))

    def test_leader_result_not_a_return(self):
        leader = _leader_result(STRICT)
        self.assertFalse(_validator_fn(leader, CRITERION, ITEMS))


class TestEndToEnd(unittest.TestCase):
    def setUp(self):
        stub.reset()
        self.contract = ComparativeRankingOracle()

    def test_agreement_stores_ranking(self):
        stub.queue_responses(_llm_for_matrix(STRICT) + _llm_for_matrix(STRICT))
        result = self.contract.rank_round("R-001", CRITERION, ITEMS_JSON)
        self.assertEqual(result["status"], "finalized")
        self.assertEqual(result["ranked_titles"],
                         ["Alpha", "Beta", "Gamma", "Delta"])
        self.assertEqual(result["pair_count"], 6)
        self.assertEqual(self.contract.get_round("R-001"), result)

    def test_leader_and_validator_prompts_identical_per_pair(self):
        stub.queue_responses(_llm_for_matrix(STRICT) + _llm_for_matrix(STRICT))
        self.contract.rank_round("R-002", CRITERION, ITEMS_JSON)
        self.assertEqual(len(stub.PROMPTS), 12)
        self.assertEqual(stub.PROMPTS[:6], stub.PROMPTS[6:])

    def test_disagreement_stores_nothing(self):
        other = dict(STRICT)
        other[(0, 1)] = 1
        stub.queue_responses(_llm_for_matrix(STRICT) + _llm_for_matrix(other))
        with self.assertRaises(stub.vm.UserError):
            self.contract.rank_round("R-003", CRITERION, ITEMS_JSON)
        self.assertIsNone(self.contract.get_round("R-003"))

    def test_contested_round_stored(self):
        stub.queue_responses(_llm_for_matrix(CYCLE) + _llm_for_matrix(CYCLE))
        result = self.contract.rank_round("R-004", CRITERION, ITEMS_JSON)
        self.assertEqual(result["status"], "contested")
        self.assertEqual(result["contested_reason"], "top_cycle")
        self.assertEqual(result["contested_group"], [0, 1, 2])
        self.assertEqual(self.contract.get_round("R-004"), result)

    def test_item_count_bounds(self):
        two = json.dumps(ITEMS[:2])
        with self.assertRaises(stub.vm.UserError):
            self.contract.rank_round("R-005", CRITERION, two)
        nine = json.dumps(ITEMS + ITEMS + ITEMS[:1])
        with self.assertRaises(stub.vm.UserError):
            self.contract.rank_round("R-006", CRITERION, nine)

    def test_invalid_items_json_rejected(self):
        with self.assertRaises(stub.vm.UserError):
            self.contract.rank_round("R-007", CRITERION, "not json")

    def test_empty_criterion_rejected(self):
        with self.assertRaises(stub.vm.UserError):
            self.contract.rank_round("R-008", "", ITEMS_JSON)

    def test_get_round_unknown_id(self):
        self.assertIsNone(self.contract.get_round("NOPE"))

    def test_minimum_three_items(self):
        items3 = json.dumps(ITEMS[:3])
        winners3 = {(0, 1): 0, (0, 2): 0, (1, 2): 1}
        stub.queue_responses(
            _llm_for_matrix(winners3, n=3) + _llm_for_matrix(winners3, n=3))
        result = self.contract.rank_round("R-009", CRITERION, items3)
        self.assertEqual(result["order"], [0, 1, 2])
        self.assertEqual(result["pair_count"], 3)


if __name__ == "__main__":
    unittest.main()
