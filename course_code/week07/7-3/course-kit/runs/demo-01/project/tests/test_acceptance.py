"""Immutable course acceptance tests; baseline failures are intentional."""
import unittest
from app.tickets import list_tickets


class AcceptanceTests(unittest.TestCase):
    def test_ac2_high_has_targets_and_excludes_others(self):
        status, r = list_tickets({"priority": "high"}, "acme")
        self.assertEqual(status, 200)
        self.assertEqual([x["id"] for x in r["items"]], ["T-104", "T-102"])
        self.assertTrue(all(x["priority"] == "high" for x in r["items"]))
        self.assertEqual(r["total"], 2)

    def test_ac2_each_legal_value(self):
        for value, ids in (("low", {"T-101"}), ("medium", {"T-103"}), ("high", {"T-102", "T-104"})):
            with self.subTest(value=value):
                status, r = list_tickets({"priority": value}, "acme")
                self.assertEqual(status, 200)
                self.assertEqual({x["id"] for x in r["items"]}, ids)

    def test_filter_before_page(self):
        _, first = list_tickets({"priority": "high", "page_size": "1"}, "acme")
        _, second = list_tickets({"priority": "high", "page_size": "1", "page": "2"}, "acme")
        self.assertEqual([x["id"] for x in first["items"]], ["T-104"])
        self.assertEqual([x["id"] for x in second["items"]], ["T-102"])
        self.assertEqual((first["total"], second["total"]), (2, 2))

    def test_ac3_invalid_priority(self):
        for value in ("other", "urgent", "HIGH", ""):
            with self.subTest(value=value):
                status, r = list_tickets({"priority": value}, "acme")
                self.assertEqual(status, 400)
                self.assertEqual(r["error"]["code"], "INVALID_PRIORITY")

    def test_filter_keeps_tenant_boundary(self):
        _, r = list_tickets({"priority": "high"}, "other")
        self.assertEqual([x["id"] for x in r["items"]], ["T-201"])
        self.assertEqual(r["total"], 1)

    def test_no_parameter_preserves_contract(self):
        _, r = list_tickets({"page": "2", "page_size": "2"}, "acme")
        self.assertEqual([x["id"] for x in r["items"]], ["T-102", "T-101"])
        self.assertEqual(r["total"], 4)
