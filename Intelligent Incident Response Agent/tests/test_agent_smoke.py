import unittest

from src.agent import run_agent


class AgentSmokeTest(unittest.TestCase):
    def test_agent_returns_expected_shape(self) -> None:
        result = run_agent(
            "Finance dashboard data is stale and today's revenue report is missing",
            notes="ETL freshness SLA missed and Airflow reported schema mismatch",
        )

        self.assertTrue(result["incident_summary"])
        self.assertTrue(result["likely_cause"])
        self.assertIn(result["incident_type"], {"authentication", "data_pipeline", "api_latency", "payment", "generic"})
        self.assertIn(result["severity_hint"], {"critical", "high", "medium", "low"})
        self.assertIsInstance(result["clarification_needed"], bool)
        self.assertIsInstance(result["tools_used"], list)
        self.assertTrue(result["agent_trace"])
        self.assertIsInstance(result["recommended_actions"], list)
        self.assertIsInstance(result["references"], list)


if __name__ == "__main__":
    unittest.main()
