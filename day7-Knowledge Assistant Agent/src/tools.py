import ast
import operator
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.vectorstores import FAISS
from langchain_core.tools import tool

try:
    from src.local_embeddings import LocalHashEmbeddings
except ModuleNotFoundError:
    from local_embeddings import LocalHashEmbeddings

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"
VECTORSTORE_DIR = BASE_DIR / "vectorstore" / "faiss_index"
load_dotenv(dotenv_path=ENV_PATH, override=True)

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
}


def safe_eval(expr: str):
    def _eval(node):
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
                return node.value
            raise ValueError("Only numeric values are allowed.")
        if isinstance(node, ast.BinOp):
            op_type = type(node.op)
            if op_type not in OPS:
                raise ValueError("Unsupported operator.")
            return OPS[op_type](_eval(node.left), _eval(node.right))
        if isinstance(node, ast.UnaryOp):
            op_type = type(node.op)
            if op_type not in OPS:
                raise ValueError("Unsupported unary operator.")
            return OPS[op_type](_eval(node.operand))
        raise ValueError("Unsupported expression.")

    return _eval(ast.parse(expr, mode="eval").body)


@tool
def calculator(expression: str) -> str:
    """Evaluate a basic arithmetic expression."""
    try:
        return str(safe_eval(expression))
    except Exception as exc:
        return f"Calculator error: {exc}"


@tool
def datetime_now() -> str:
    """Return the current local date and time."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@tool
def email_template_generator(context: str) -> str:
    """Generate a simple professional email template from the given context."""
    return (
        "Subject: Request\n\n"
        "Dear Team,\n\n"
        f"I am writing regarding: {context}.\n"
        "Please let me know if any additional information is required.\n\n"
        "Best regards,\n"
        "Anusha"
    )


@tool
def knowledge_search(query: str) -> str:
    """Search the local knowledge base and return top chunks with sources."""
    if not VECTORSTORE_DIR.exists():
        return (
            f"Knowledge base not found at {VECTORSTORE_DIR}. "
            "Run the index builder before asking document questions."
        )

    try:
        embeddings = LocalHashEmbeddings()
        vectorstore = FAISS.load_local(
            str(VECTORSTORE_DIR),
            embeddings,
            allow_dangerous_deserialization=True,
        )
        docs = vectorstore.similarity_search(query, k=3)
    except Exception as exc:
        return f"Knowledge search error: {exc}"

    if not docs:
        return "No relevant documents found."

    results = []
    for index, doc in enumerate(docs, start=1):
        source = Path(doc.metadata.get("source", "unknown_source")).name
        content = " ".join(doc.page_content.strip().split())
        results.append(f"[Source {index}: {source}] {content}")

    return "\n\n".join(results)


if __name__ == "__main__":
    print("This file defines reusable tools for the knowledge assistant.")
    print("Run main.py to use the full app, or call individual tools from Python.")
