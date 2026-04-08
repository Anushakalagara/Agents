from src.tools import calculator, email_template_generator


def test_calculator_basic():
    result = calculator.invoke({"expression": "10 + 5"})
    assert "15" in result


def test_email_template():
    result = email_template_generator.invoke(
        {"context": "Request leave for 2 days due to travel"}
    )
    assert "Dear Team" in result
    assert "Best regards" in result
