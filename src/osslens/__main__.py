"""Command-line entry point for osslens."""

import sys

from coding_best_practices_for_oss.cli import main as run


def main() -> int:
    return run(prog="osslens")


if __name__ == "__main__":
    sys.exit(main())
