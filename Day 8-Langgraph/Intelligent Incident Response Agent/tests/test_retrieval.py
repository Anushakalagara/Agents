import unittest
from pathlib import Path

from src.retrieval import retrieve_references


class RetrievalTest(unittest.TestCase):
    def test_retrieval_returns_relevant_runbook(self) -> None:
        data_dir = Path(__file__).resolve().parent.parent / "data"
        refs = retrieve_references(
            "SSO login failures for multiple customers after certificate rotation",
            "New sessions fail with token validation error",
            data_dir,
        )

        self.assertTrue(refs)
        self.assertTrue(any("auth" in ref.source.lower() for ref in refs))

    def test_runbooks_rank_ahead_of_incident_notes(self) -> None:
        data_dir = Path(__file__).resolve().parent.parent / "data"
        refs = retrieve_references(
            "SSO login failures for multiple customers after certificate rotation",
            "Existing sessions still work but new logins fail with token validation error",
            data_dir,
        )

        self.assertTrue(refs)
        self.assertIn("/runbooks/", refs[0].source)


if __name__ == "__main__":
    unittest.main()
