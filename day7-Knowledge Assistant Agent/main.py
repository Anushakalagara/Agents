import argparse
from src.agent import run_agent
from src.evaluator import run_eval, print_eval_summary
from src.ingest import build_vectorstore

def main():
    parser = argparse.ArgumentParser(description="POC 1 Knowledge Assistant Agent")
    parser.add_argument("query", nargs="?", help="User query for the assistant")
    parser.add_argument("--build-index", action="store_true", help="Build the vector index")
    parser.add_argument("--eval", action="store_true", help="Run evaluation dataset")

    args = parser.parse_args()

    if args.build_index:
        doc_count, chunk_count = build_vectorstore()
        print(f"Index built from {doc_count} docs and {chunk_count} chunks.")
        return

    if args.eval:
        rows = run_eval()
        print_eval_summary(rows)
        return

    if args.query:
        result = run_agent(args.query)
        print(result)
        return

    print("Usage examples:")
    print('  python main.py --build-index')
    print('  python main.py "What is the leave policy?"')
    print('  python main.py --eval')

if __name__ == "__main__":
    main()