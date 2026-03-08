from __future__ import annotations

import argparse
import asyncio


def main() -> None:
    parser = argparse.ArgumentParser(description="Earn Money Agent - 商机发现")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run the pipeline once and exit",
    )
    args = parser.parse_args()

    if args.once:
        from earn_agent.app import run_once

        asyncio.run(run_once())
    else:
        from earn_agent.app import run_scheduled

        asyncio.run(run_scheduled())


if __name__ == "__main__":
    main()
