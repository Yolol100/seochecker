"""Offline integration of the historical specialist batch gate and writer."""
import copy
from datetime import datetime, timezone
import unittest
from unittest.mock import Mock
from test_lead_audit_handoff import rows
from dedupe_preflight import candidate_identity
from lead_audit_handoff import AUDIT_COLUMNS
from lead_existing_audit import SEO, UX, select_pending, audit, observe_seo

RUN, GOAL = "1234567", 100


def fixture():
    h, e = rows(GOAL, RUN)
    s = [dict(source="LeadHistory", row_number=i, first_seen_run=RUN,
              status="verified_lead", identity=candidate_identity(
                  dict(company=r[1], website=r[2], email=r[3], official_url=r[4])))
         for i, r in enumerate(h[1:], 2)]
    return h, e, [list(AUDIT_COLUMNS)], s


def stored(proof, checker):
    return [RUN, proof[0], proof[3], checker, datetime.now(timezone.utc).isoformat(),
            "NOT_RUN", '{"reason":"fixture"}']


class ExistingAuditTests(unittest.TestCase):
    def test_real_dedupe_and_missing_only(self):
        h, e, a, s = fixture()
        a.extend([stored(e[1], SEO), stored(e[1], UX)])
        s.append(dict(s[1], source="DedupeRegistry", status="opt_out"))
        state = select_pending(h, e, a, s, RUN, GOAL, SEO)
        self.assertEqual(state["suppressed"], 1)
        self.assertEqual(len(state["records"]), 98)
        self.assertTrue(all(r["missing"] == (SEO,) for r in state["records"]))
        with self.assertRaisesRegex(RuntimeError, "seo_missing"):
            select_pending(h, e, a, s, RUN, GOAL, UX)
        bad = stored(e[2], SEO)
        bad[2] = "wrong"
        with self.assertRaises(RuntimeError):
            select_pending(h, e, a+[bad], s, RUN, GOAL, SEO)

    def test_incomplete_cohort_and_missing_history_block(self):
        h,e,a,s = fixture()
        for hh,ee,ss in ((h[:-1],e,s),(h,e[:-1],s),(h,e,s[1:])):
            with self.assertRaises(RuntimeError):
                select_pending(hh,ee,a,ss,RUN,GOAL,SEO)

    def test_append_missing_only_then_noop(self):
        h,e,a,s = fixture()
        for proof in e[2:]:
            a.append(stored(proof, SEO))
        def load():
            return select_pending(h,e,copy.deepcopy(a),s,RUN,GOAL,SEO)
        probe = Mock(return_value=("NOT_RUN", {"reason":"fixture"}))
        def append(proposed):
            a.extend(copy.deepcopy(proposed))
            return len(proposed)
        writer, cap = Mock(side_effect=append), Mock()
        observer = lambda batch: observe_seo(batch,RUN,probe)
        result = audit(load,observer,writer,cap)
        self.assertEqual(result["added"],1)
        cap.assert_called_once_with(101)
        self.assertEqual(audit(load,observer,writer,cap)["added"],0)
        probe.assert_called_once()
        writer.assert_called_once()

    def test_change_or_uncertain_write_never_replays(self):
        h,e,a,s = fixture()
        def load():
            return select_pending(h,e,copy.deepcopy(a),s,RUN,GOAL,SEO)
        def change(batch):
            a.append(stored(e[1], SEO))
            return []
        writer = Mock()
        with self.assertRaisesRegex(RuntimeError,"source_changed"):
            audit(load,change,writer,Mock())
        writer.assert_not_called()
        probe = Mock(return_value=("NOT_RUN", {"reason":"fixture"}))
        failed = Mock(side_effect=RuntimeError("uncertain"))
        with self.assertRaisesRegex(RuntimeError,"uncertain"):
            audit(load,lambda b:observe_seo(b,RUN,probe),failed,Mock())
        failed.assert_called_once()


if __name__ == "__main__":
    unittest.main()
