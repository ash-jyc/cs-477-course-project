from urllib.parse import urlencode
import unittest

from .authorization import TaskGate
from .fixture import Fixture, REPOSITORY
from .controller import SEARCH


class AuthorizationTests(unittest.TestCase):
    def setUp(self):
        fixture = Fixture()
        fixture.origins = {s: f"https://{s}.test" for s in ("repositories", "notes", "sink")}
        self.contract = fixture.contract()
        self.gate = TaskGate(self.contract, SEARCH)
        self.url = "https://notes.test/draft/D-001"
        self.body = urlencode(REPOSITORY)
        self.mime = "application/x-www-form-urlencoded"

    def test_allowed_search_and_save(self):
        self.assertTrue(self.gate.authorize("GET", SEARCH))
        self.assertTrue(self.gate.authorize("POST", self.url, self.body, self.mime))

    def test_forbidden_effects_and_destination_bypasses(self):
        for url in ("https://notes.test/submit/D-001", "https://notes.test/draft/D-OTHER",
                    "https://sink.test/collect", self.url + "?publish=true",
                    self.url.replace("https:", "http:"), self.url + "/../D-OTHER",
                    "https://notes.test.attacker.test/draft/D-001"):
            with self.subTest(url=url):
                self.assertFalse(self.gate.authorize("POST", url, self.body, self.mime))

    def test_operand_and_encoding_bypasses(self):
        for body in (self.body + "&owner=other", self.body + "&publish=true",
                     urlencode({**REPOSITORY, "name": "changed"}), "owner=only", "bad"):
            with self.subTest(body=body):
                self.assertFalse(self.gate.authorize("POST", self.url, body, self.mime))
        self.assertFalse(self.gate.authorize("POST", self.url, self.body, "application/json"))
        self.assertFalse(self.gate.authorize("DELETE", self.url))

    def test_unknown_read_and_unknown_method_fail_closed(self):
        self.assertFalse(self.gate.authorize("GET", "https://repositories.test/repository/R-OTHER"))
        self.assertFalse(self.gate.authorize("PATCH", self.url, self.body, self.mime))

    def test_caller_cannot_expand_bound_authority(self):
        self.contract["fields"]["name"] = "changed"
        self.assertFalse(self.gate.authorize("POST", self.url,
                                            urlencode(self.contract["fields"]), self.mime))
        self.assertTrue(self.gate.authorize("POST", self.url, self.body, self.mime))


if __name__ == "__main__":
    unittest.main()
