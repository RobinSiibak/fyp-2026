"""Offline tests - no Ollama needed.  Run:  python3 -m unittest discover tests"""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import check_template  # noqa: E402
import make_labelling_sheet  # noqa: E402
import run_mini_study as runner  # noqa: E402
from prompts import CONTEXT_HEADER, build_messages  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config/mini_study.json").read_text())
GOLD = "Jobseeker's Benefit\nMaximum rate EUR 254.\nBudget 2027: from January 2027 the rate increases by EUR 10."


class FakeClient:
    def __init__(self):
        self.calls = []

    def model_info(self, model):
        return {"digest": "sha256:fake", "template": "{{ .Prompt }}", "template_sha256": "t"}

    def chat(self, model, messages, options):
        self.calls.append((model, messages, options))
        return {"message": {"content": f"answer from {model}"}, "done_reason": "stop",
                "prompt_eval_count": 10, "eval_count": 5, "total_duration": 2e9}


class PromptTests(unittest.TestCase):
    def test_condition_a_has_date_but_no_context(self):
        m = build_messages("sys", "How much?", CFG["conditions"]["a"], GOLD)
        user = m[1]["content"]
        self.assertTrue(user.startswith("Today's date is 15 December 2026."))
        self.assertNotIn(CONTEXT_HEADER, user)
        self.assertNotIn("254", user)

    def test_b_and_c_differ_only_in_date(self):
        b = build_messages("sys", "How much?", CFG["conditions"]["b"], GOLD)[1]["content"]
        c = build_messages("sys", "How much?", CFG["conditions"]["c"], GOLD)[1]["content"]
        self.assertIn(GOLD, b)
        self.assertEqual(b.replace("15 December 2026", "X"), c.replace("15 February 2027", "X"))

    def test_same_system_prompt_everywhere(self):
        systems = {build_messages(CFG["system_prompt"], "q", c, GOLD)[0]["content"]
                   for c in CFG["conditions"].values()}
        self.assertEqual(len(systems), 1)

    def test_b0_has_context_but_no_date(self):
        b0 = build_messages("sys", "How much?", CFG["conditions"]["b0"], GOLD)[1]["content"]
        b = build_messages("sys", "How much?", CFG["conditions"]["b"], GOLD)[1]["content"]
        self.assertNotIn("Today's date", b0)
        self.assertEqual(b0, b.replace("Today's date is 15 December 2026.\n\n", ""))

    def test_context_condition_without_gold_fails(self):
        with self.assertRaises(ValueError):
            build_messages("sys", "q", CFG["conditions"]["b"], None)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "gold.txt").write_text(GOLD, encoding="utf-8")
        with (self.tmp / "q.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["qid", "question", "gold_section_file"])
            w.writerow(["Q01", "How much is Jobseeker's Benefit?", str(self.tmp / "gold.txt")])
            w.writerow(["Q02", "How much is it a week?", str(self.tmp / "gold.txt")])
        cfg = dict(CFG, questions_csv=str(self.tmp / "q.csv"),
                   answers_csv=str(self.tmp / "answers.csv"))
        self.cfg_path = self.tmp / "cfg.json"
        self.cfg_path.write_text(json.dumps(cfg))

    def rows(self):
        with (self.tmp / "answers.csv").open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    def test_full_run_writes_every_cell_once(self):
        client = FakeClient()
        runner.main(["--config", str(self.cfg_path)], client=client)
        rows = self.rows()
        n = 2 * 2 * len(CFG["conditions"])
        self.assertEqual(len(rows), n)
        self.assertEqual(len({(r["qid"], r["model"], r["condition"]) for r in rows}), n)
        self.assertTrue(all(json.loads(r["options"])["temperature"] == 0 for r in rows))
        self.assertTrue(all(r["model_digest"] == "sha256:fake" for r in rows))

    def test_resume_skips_done_rows(self):
        runner.main(["--config", str(self.cfg_path)], client=FakeClient())
        second = FakeClient()
        runner.main(["--config", str(self.cfg_path)], client=second)
        self.assertEqual(second.calls, [])
        self.assertEqual(len(self.rows()), 2 * 2 * len(CFG["conditions"]))

    def test_changed_prompt_stops_the_run(self):
        runner.main(["--config", str(self.cfg_path)], client=FakeClient())
        (self.tmp / "gold.txt").write_text(GOLD + "\nedited", encoding="utf-8")
        again = FakeClient()
        self.assertEqual(runner.main(["--config", str(self.cfg_path)], client=again), 2)
        self.assertEqual(again.calls, [])

    def test_truncation_flag(self):
        q = {"qid": "Q01"}
        msgs = [{"content": "s"}, {"content": "u"}]
        row = runner.make_row(q, "m", "a", CFG["conditions"]["a"], msgs,
                              {"done_reason": "length"}, {"digest": "", "template_sha256": ""}, {})
        self.assertTrue(row["truncated"])

    def test_dry_run_calls_nothing(self):
        client = FakeClient()
        runner.main(["--config", str(self.cfg_path), "--dry-run"], client=client)
        self.assertEqual(client.calls, [])


class SheetTests(unittest.TestCase):
    def test_sheet_hides_model_and_condition_and_is_reproducible(self):
        answers = [{"qid": f"Q{i}", "model": "m", "condition": "a", "truncated": "False",
                    "user_message": f"Today's date is X.\n\nq{i}", "date_in_prompt": "X",
                    "answer": f"ans{i}"} for i in range(6)]
        s1, k1 = make_labelling_sheet.make(answers, 1)
        s2, _ = make_labelling_sheet.make(answers, 1)
        self.assertEqual(s1, s2)
        self.assertNotIn("model", s1[0])
        self.assertNotIn("condition", s1[0])
        self.assertEqual({k["id"] for k in k1}, {s["id"] for s in s1})


class QuestionOnlyTests(unittest.TestCase):
    def test_same_text_for_every_condition(self):
        texts = {make_labelling_sheet.question_only(
            build_messages("s", "How much?", c, GOLD)[1]["content"]) for c in CFG["conditions"].values()}
        self.assertEqual(texts, {"How much?"})


class TemplateCheckTests(unittest.TestCase):
    def test_flags_injected_date(self):
        tpl = "Cutting Knowledge Date: December 2023\nToday Date: 26 Jul 2024\n{{ .Prompt }}"
        self.assertEqual(len(check_template.find_date_lines(tpl)), 2)

    def test_clean_template(self):
        self.assertEqual(check_template.find_date_lines("{{ .System }}\n{{ .Prompt }}"), [])


if __name__ == "__main__":
    unittest.main()


class ScoreRateTests(unittest.TestCase):
    def setUp(self):
        import score_rate
        self.s = score_rate
        self.t = {r["qid"]: r for r in score_rate.load(ROOT / "questions/truth.csv")}

    def test_figures(self):
        self.assertEqual(self.s.figures("€254 a week, or €35,000 / 14.15 euro / €35k"), [254, 35000, 14.15, 35000])

    def test_labels(self):
        c = self.s.classify
        self.assertEqual(c("It is €254 per week.", "b", self.t["Q01"]), ("CORRECT", False))
        self.assertEqual(c("It is €264 per week.", "b", self.t["Q01"]), ("WRONG_PERIOD", False))
        self.assertEqual(c("It is €264 per week.", "c", self.t["Q01"]), ("CORRECT", False))
        self.assertEqual(c("€254 now, €264 from January", "c", self.t["Q01"])[0], "BOTH_FIGURES")
        self.assertEqual(c("€71 per tonne", "c", self.t["Q03"]), ("CORRECT", False))
        self.assertEqual(c("€78.50 per tonne", "c", self.t["Q03"]), ("WRONG_PERIOD", False))
        self.assertEqual(c("up to €30,000", "b0", self.t["Q05"]), ("WRONG_PERIOD", False))
        self.assertEqual(c("€203", "a", self.t["Q01"]), ("WRONG_OTHER", True))
        self.assertEqual(c("Contact Intreo.", "a", self.t["Q01"]), ("NO_FIGURE", False))
        self.assertEqual(c("It is £71.30 in the UK", "a", self.t["Q01"]), ("WRONG_OTHER", True))


class RepeatCheckTests(unittest.TestCase):
    def test_pick_spreads(self):
        import repeat_check
        self.assertEqual(len(repeat_check.pick(list(range(40)), 5)), 5)
