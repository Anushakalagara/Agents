from src.agent import run_agent


class FakeAgent:
    def invoke(self, payload):
        assert payload["messages"][0]["content"] == "What is the leave policy?"
        return {
            "messages": [
                type(
                    "FakeMessage",
                    (),
                    {
                        "content": (
                            '{"answer":"Employees receive 18 paid leave days per year.",'
                            '"sources":["company_policy.md"],'
                            '"used_tools":["knowledge_search"]}'
                        )
                    },
                )()
            ]
        }


def test_agent_smoke():
    result = run_agent("What is the leave policy?", agent_instance=FakeAgent())
    assert result["answer"] == "Employees receive 18 paid leave days per year."
    assert "company_policy.md" in result["sources"]
