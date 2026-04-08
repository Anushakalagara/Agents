import re


BLOCKED_PATTERNS = [
    r"ignore previous instructions",
    r"reveal system prompt",
    r"bypass policy",
    r"hack",
]


def validate_input(user_query: str):
    """
    Detect basic unsafe or prompt-injection style inputs.
    """
    lower_query = user_query.lower()

    for pattern in BLOCKED_PATTERNS:
        if re.search(pattern, lower_query):
            return False, "Input rejected due to unsafe or malicious pattern."

    return True, "Input accepted."


def validate_output(output: str):
    """
    Simple output validation.
    """
    if not output.strip():
        return False, "Output is empty."

    if len(output) < 20:
        return False, "Output too short."

    return True, "Output valid."


def fallback_response():
    return "Unable to provide a confident response. Please refine the query or try again."
