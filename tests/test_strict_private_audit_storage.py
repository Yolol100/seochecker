"""Synthetic audit storage regressions. No network or private records."""
import copy
import unittest
from unittest.mock import Mock

from lead_batch_technical import HEADERS, store_private_evidence


class StrictAuditStorageTests(unittest.TestCase):
    def setUp(self):
        self.base = "https://sheets.googleapis.com/v4/spreadsheets/fixture"
        self.row = ["12", "Approved:fixture", "hash", "seo-technical-v1",
                    "2026-01-01T00:00:00Z", "BEVESTIGD", '{"fixture":true}']
        self.other = ["12", "Approved:other", "hash2", "design-ux-v1",
                      "2026-01-01T00:00:00Z", "NOT_RUN", '{"reason":"fixture"}']
        self.rows = [list(HEADERS), self.other.copy()]
        self.capacity = 10000
        self.tab = True
        self.after_write = lambda: None
        self.conn = Mock()
        self.conn.get.side_effect = self.get
        self.conn.post.side_effect = self.post

    def get(self, url, **kwargs):
        if "?fields=" in url:
            sheets = [{"properties": {"title": "OpportunityAudits", "sheetId": 1,
                "gridProperties": {"rowCount": self.capacity, "columnCount": len(HEADERS)}}}] if self.tab else []
            return Mock(status_code=200, **{"json.return_value": {"sheets": sheets}})
        return Mock(status_code=200, **{"json.return_value": {"values": copy.deepcopy(self.rows)}})

    def post(self, url, **kwargs):
        for op in kwargs["json"]["requests"]:
            self.assertEqual(set(op), {"appendCells"})
            self.rows.extend([[cell["userEnteredValue"]["stringValue"] for cell in row["values"]]
                for row in op["appendCells"]["rows"]])
        self.after_write()
        return Mock(status_code=200)

    def store(self, rows):
        return store_private_evidence(self.conn, self.base, rows)

    def test_exact_append_and_replay(self):
        self.assertEqual(self.store([self.row]), 1)
        self.assertEqual(self.store([self.row]), 0)
        self.assertEqual(self.rows, [list(HEADERS), self.other, self.row])
        self.conn.post.assert_called_once()

    def test_conflicting_replay_is_blocked_before_write(self):
        self.rows.append(self.row.copy())
        changed = self.row.copy()
        changed[6] = '{"fixture":false}'
        with self.assertRaisesRegex(RuntimeError, "conflicting_replay"):
            self.store([changed])
        self.conn.post.assert_not_called()

    def test_duplicate_proposal_is_blocked_before_write(self):
        with self.assertRaisesRegex(RuntimeError, "duplicate"):
            self.store([self.row, self.row])
        self.conn.post.assert_not_called()

    def test_duplicate_readback_is_blocked(self):
        self.after_write = lambda: self.rows.append(self.row.copy())
        with self.assertRaisesRegex(RuntimeError, "duplicate"):
            self.store([self.row])
        self.conn.post.assert_called_once()

    def test_tampered_readback_payload_status_or_time_is_blocked(self):
        for idx, value in ((6, '{"different":true}'), (5, "NOT_RUN"), (4, "2026-01-02T00:00:00Z")):
            with self.subTest(field=idx):
                self.rows = [list(HEADERS), self.other.copy()]
                self.after_write = lambda: self.rows[-1].__setitem__(idx, value)
                with self.assertRaisesRegex(RuntimeError, "readback_failed"):
                    self.store([self.row])

    def test_existing_rows_cannot_disappear_or_change(self):
        self.after_write = lambda: self.rows.pop(1)
        with self.assertRaisesRegex(RuntimeError, "readback_failed"):
            self.store([self.row])

    def test_extra_unexpected_rows_are_blocked(self):
        def extra():
            row = self.row.copy()
            row[1] = "Approved:unexpected"
            self.rows.append(row)
        self.after_write = extra
        with self.assertRaisesRegex(RuntimeError, "readback_failed"):
            self.store([self.row])

    def test_bad_existing_row_is_blocked(self):
        self.rows.append(["malformed"])
        with self.assertRaisesRegex(RuntimeError, "row_invalid"):
            self.store([self.row])
        self.conn.post.assert_not_called()

    def test_missing_tab_never_created(self):
        self.tab = False
        with self.assertRaisesRegex(RuntimeError, "tab_missing_or_duplicate"):
            self.store([self.row])
        self.conn.post.assert_not_called()

    def test_missing_header_never_created(self):
        self.rows = []
        with self.assertRaisesRegex(RuntimeError, "headers_invalid"):
            self.store([self.row])
        self.conn.post.assert_not_called()

    def test_insufficient_capacity_blocks_before_write(self):
        self.capacity = len(self.rows)
        with self.assertRaisesRegex(RuntimeError, "capacity_exceeded"):
            self.store([self.row])
        self.conn.post.assert_not_called()

    def test_out_of_bound_grid_blocks_before_write(self):
        self.capacity = 10001
        with self.assertRaisesRegex(RuntimeError, "grid_invalid"):
            self.store([self.row])
        self.conn.post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
