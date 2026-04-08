from datetime import datetime
from pathlib import Path
from langchain_core.tools import tool
import ast
import operator


# ==========================================================
# 1. SAFE CALCULATOR SETUP
# ==========================================================
# We do NOT use raw eval() because it is unsafe.
# Instead, we parse the expression using Python's AST module
# and allow only basic arithmetic operators.

ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
}


def safe_calculate(expression: str):
    """
    Safely evaluate a basic arithmetic expression using AST.
    Allowed examples:
    - 2 + 3
    - (10 * 5) / 2
    - 2 ** 3
    """

    def _evaluate(node):
        if isinstance(node, ast.Constant):  # numbers like 5, 10
            if isinstance(node.value, (int, float)):
                return node.value
            raise ValueError("Only numbers are allowed.")

        elif isinstance(node, ast.BinOp):  # binary operations like 2 + 3
            op_type = type(node.op)
            if op_type not in ALLOWED_OPERATORS:
                raise ValueError(f"Operator {op_type.__name__} is not allowed.")
            left = _evaluate(node.left)
            right = _evaluate(node.right)
            return ALLOWED_OPERATORS[op_type](left, right)

        elif isinstance(node, ast.UnaryOp):  # unary operations like -5
            op_type = type(node.op)
            if op_type not in ALLOWED_OPERATORS:
                raise ValueError(f"Unary operator {op_type.__name__} is not allowed.")
            operand = _evaluate(node.operand)
            return ALLOWED_OPERATORS[op_type](operand)

        raise ValueError("Unsupported expression.")

    parsed = ast.parse(expression, mode="eval")
    return _evaluate(parsed.body)


# ==========================================================
# 2. TOOL: CALCULATOR
# ==========================================================
@tool
def calculator(expression: str) -> str:
    """
    Evaluate a basic arithmetic expression.
    Examples:
    - 45 * 12
    - (25 + 5) * 3
    """
    try:
        result = safe_calculate(expression)
        return str(result)
    except Exception as e:
        return f"Calculator error: {e}"


# ==========================================================
# 3. TOOL: DATETIME
# ==========================================================
@tool
def datetime_now() -> str:
    """
    Return the current local date and time.
    """
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ==========================================================
# 4. TOOL: FILE READER
# ==========================================================
@tool
def file_reader(file_path: str) -> str:
    """
    Read a local .txt or .md file and return its contents.
    Only text and markdown files are supported.
    """
    try:
        path = Path(file_path)

        if not path.exists():
            return f"File reader error: File not found -> {file_path}"

        if path.suffix.lower() not in [".txt", ".md"]:
            return "File reader error: Only .txt and .md files are supported."

        return path.read_text(encoding="utf-8")

    except Exception as e:
        return f"File reader error: {e}"


# ==========================================================
# 5. TOOL: WEB SEARCH STUB
# ==========================================================
# This is a mock search tool for Day 4.
# Your plan explicitly allows stub/mock web search.
@tool
def web_search_stub(query: str) -> str:
    """
    Search the web for information. This Day 4 version is a stub/mock tool.
    """
    mock_knowledge = {
        "langchain": "LangChain is a framework for building LLM-powered applications and agents.",
        "react agents": "ReAct agents reason step by step, choose tools, observe results, and continue until completion.",
        "python decorators": "Python decorators modify or extend the behavior of functions or methods."
    }

    return mock_knowledge.get(
        query.strip().lower(),
        f"Mock search result for: {query}"
    )