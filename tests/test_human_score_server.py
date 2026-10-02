from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "human_score_server.py"
SPEC = importlib.util.spec_from_file_location("human_score_server", MODULE_PATH)
human_score = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(human_score)


class HumanScoreTests(unittest.TestCase):
    def payload(self, **overrides):
        data = {
            "task_id": "V-01",
            "blind_id": "A",
            "status": "submitted",
            "undeliverable": False,
            "dimensions": {"structure": 25, "correctness": 18, "animation": 15, "clarity": 20},
            "notes": "座位和脚踏的结构已核对",
        }
        data.update(overrides)
        return data

    def test_blind_mapping_is_complete_and_stable(self):
        for task_id in human_score.TASK_IDS:
            mapping = human_score.blind_map(task_id)
            self.assertEqual(list(mapping), list("ABC"))
            self.assertEqual(set(mapping.values()), set(human_score.CONDITIONS))
            self.assertEqual(mapping, human_score.blind_map(task_id))

    def test_user_score_is_sum_of_task_rubric(self):
        task, blind, rating = human_score.validate_rating(self.payload())
        self.assertEqual((task, blind), ("V-01", "A"))
        self.assertEqual(rating["score"], 78)

    def test_draft_does_not_count_as_score(self):
        _, _, rating = human_score.validate_rating(self.payload(status="draft", notes="", dimensions={}))
        self.assertIsNone(rating["score"])
        self.assertEqual(rating["status"], "draft")

    def test_undeliverable_is_explicit_human_zero(self):
        _, _, rating = human_score.validate_rating(self.payload(undeliverable=True, dimensions={}, notes="脚本中途截断无法运行"))
        self.assertEqual(rating["score"], 0)

    def test_rejects_missing_dimension_and_short_reason(self):
        with self.assertRaises(ValueError):
            human_score.validate_rating(self.payload(dimensions={"structure": 20}))
        with self.assertRaises(ValueError):
            human_score.validate_rating(self.payload(notes="差"))

    def test_rejects_out_of_range_score_or_unknown_artifact(self):
        with self.assertRaises(ValueError):
            human_score.validate_rating(self.payload(dimensions={"structure": 31, "correctness": 18, "animation": 15, "clarity": 20}))
        with self.assertRaises(ValueError):
            human_score.validate_rating(self.payload(blind_id="D"))
        with self.assertRaises(ValueError):
            human_score.validate_rating(self.payload(blind_id=1))

    def test_conditions_not_revealed_until_all_submitted(self):
        state = human_score.empty_state()
        public = human_score.public_state(state)
        self.assertFalse(public["revealed"])
        self.assertNotIn("condition_map", public)
        state["ratings"] = {
            task_id: {blind: {"status": "submitted", "score": 0} for blind in "ABC"}
            for task_id in human_score.TASK_IDS
        }
        public = human_score.public_state(state)
        self.assertTrue(public["revealed"])
        self.assertEqual(public["submitted"], 12)
        self.assertIn("condition_map", public)


if __name__ == "__main__":
    unittest.main()
