"""Entry point: read a program, run each stage, print the result.

Usage (from the repository root):
    py src/main.py                      check the example program from the instructions
    py src/main.py FILE                 check a file
    py src/main.py FILE --semantic      also run the semantic checks
"""

import argparse
import sys

from errors import CheckerError
from lexer import Lexer
from parser import Parser
from semantic import SemanticChecker

# The example program from the project instructions.
PDF_EXAMPLE = """int arr[5];
arr[2] = 10;
arr = {1, 2, 3, 4, 5};
"""


def check_source(source: str, semantic: bool = False) -> str:
    """Run every stage on the source text.

    Returns "valid", or the text of the first error found.
    """
    try:
        tokens = Lexer(source).tokenize()
        statements = Parser(tokens).parse()
        if semantic:
            SemanticChecker().check(statements)
    except CheckerError as error:
        return str(error)
    except RecursionError:
        # The grammar allows any nesting depth, but the recursive-descent
        # parser keeps one Python stack frame per level, and Python's stack
        # is limited (about 1000 frames by default). See the report, Sec. VI.
        return "Error: braces are nested too deeply for this implementation"
    return "valid"


def main(argv=None) -> int:
    """Command-line entry point. Returns the exit code (0 = valid, 1 = error, 2 = bad usage)."""
    arg_parser = argparse.ArgumentParser(
        description="Array Initialization and Access Syntax Checker")
    arg_parser.add_argument("file", nargs="?",
                            help="program file to check (default: the example from the instructions)")
    arg_parser.add_argument("--semantic", action="store_true",
                            help="also run the semantic checks")
    args = arg_parser.parse_args(argv)

    if args.file:
        try:
            # utf-8-sig reads normal UTF-8 and also skips the invisible BOM
            # that some Windows programs put at the start of a file.
            with open(args.file, encoding="utf-8-sig") as f:
                source = f.read()
        except OSError as error:
            print(f"Could not read file: {error}")
            return 2
        except UnicodeDecodeError:
            print(f"Could not read file: {args.file} is not saved as UTF-8")
            return 2
    else:
        source = PDF_EXAMPLE
        print("No file given. Checking the example program from the instructions:")
        print(source)

    result = check_source(source, args.semantic)
    print(result)
    return 0 if result == "valid" else 1


if __name__ == "__main__":
    sys.exit(main())
