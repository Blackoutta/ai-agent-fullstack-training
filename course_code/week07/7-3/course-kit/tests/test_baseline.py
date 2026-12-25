import unittest
from app.tickets import list_tickets


class BaselineTests(unittest.TestCase):
    def test_unchanged_order_and_total(self):
        status, result = list_tickets({}, "acme")
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 4)
        self.assertEqual([x["id"] for x in result["items"]], ["T-104", "T-103", "T-102", "T-101"])

    def test_pagination(self):
        _, result = list_tickets({"page": "2", "page_size": "2"}, "acme")
        self.assertEqual([x["id"] for x in result["items"]], ["T-102", "T-101"])
        self.assertEqual(result["total"], 4)

    def test_tenant_isolation(self):
        _, result = list_tickets({}, "other")
        self.assertEqual({x["tenant_id"] for x in result["items"]}, {"other"})
        self.assertEqual(result["total"], 2)

    def test_unknown_tenant_empty(self):
        _, result = list_tickets({}, "missing")
        self.assertEqual(result["items"], [])

    def test_invalid_pagination(self):
        for query in ({"page": "0"}, {"page_size": "101"}, {"page": "bad"}):
            with self.subTest(query=query):
                status, result = list_tickets(query, "acme")
                self.assertEqual((status, result["error"]["code"]), (400, "INVALID_PAGINATION"))

    def test_page_beyond_end(self):
        _, result = list_tickets({"page": "100"}, "acme")
        self.assertEqual(result["items"], [])
        self.assertEqual(result["total"], 4)
