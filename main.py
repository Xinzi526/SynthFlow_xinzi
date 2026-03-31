import argparse
import json
import logging
import sys

from errors import QueryValidationError, SynthFlowError
from logging_config import configure_logging
from pipeline import SynthFlowPipeline
from storage import JSONLStorage


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the SynthFlow Stage 8 prototype.")
    parser.add_argument(
        "--query",
        type=str,
        help="Single-turn user query. If omitted, the program enters multi-turn interactive mode.",
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="WARNING",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Logging verbosity for SynthFlow diagnostics.",
    )
    parser.add_argument(
        "--storage-dir",
        type=str,
        default="artifacts",
        help="Directory used to persist run artifacts and session snapshots.",
    )
    return parser.parse_args()


def print_result(result: object) -> None:
    print(f"Intent: {result.intent}")
    print(f"Complexity: {result.complexity}")
    print(f"Answer: {result.answer}")
    print("StructuredSample:")
    print(json.dumps(result.sample, ensure_ascii=False, indent=2))
    print("Evaluation:")
    print(json.dumps(result.evaluation, ensure_ascii=False, indent=2))
    print("Persistence:")
    print(json.dumps(result.persistence, ensure_ascii=False, indent=2))


def run_single_turn(pipeline: SynthFlowPipeline, query: str) -> int:
    logger = logging.getLogger(__name__)
    if not query:
        print("Error: query must not be empty.", file=sys.stderr)
        return 1

    try:
        result = pipeline.run(query)
    except QueryValidationError as exc:
        logger.warning("Validation failed for query=%r: %s", query, exc)
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except SynthFlowError as exc:
        logger.error("Handled SynthFlow error for query=%r: %s", query, exc)
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        logger.exception("Unhandled CLI failure for query=%r", query)
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print_result(result)
    return 0


def run_interactive_session(pipeline: SynthFlowPipeline) -> int:
    logger = logging.getLogger(__name__)
    print("进入多轮对话模式。输入 exit 或 quit 退出，输入 /reset 清空上下文。")

    while True:
        try:
            query = input("User> ").strip()
        except EOFError:
            print()
            return 0

        if not query:
            print("Error: query must not be empty.", file=sys.stderr)
            continue

        if query.lower() in {"exit", "quit"}:
            return 0

        if query == "/reset":
            pipeline.reset_session()
            logger.info("User requested interactive session reset")
            print("Session reset.")
            continue

        exit_code = run_single_turn(pipeline, query)
        if exit_code != 0:
            return exit_code


def main() -> int:
    args = parse_args()
    configure_logging(args.log_level)
    pipeline = SynthFlowPipeline(storage=JSONLStorage(args.storage_dir))

    if args.query is not None:
        return run_single_turn(pipeline, args.query.strip())

    return run_interactive_session(pipeline)


if __name__ == "__main__":
    raise SystemExit(main())
