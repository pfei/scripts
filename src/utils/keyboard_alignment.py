import getpass
import sys
from typing import Tuple


def is_agnostic(phrase: str) -> Tuple[bool, str]:
    """
    Evaluates if a string is fully keyboard-agnostic.
    Strictly permits only A-Z (case-insensitive) and spaces.
    """
    if not phrase:
        return False, "Input is empty."

    for char in phrase:
        # Check if the character is an English letter (A-Z) or a space
        # This excludes accents, ligatures, digits, and punctuation
        if not (char.isalpha() and ord(char) < 128) and char != " ":
            return False, f"Contains non-agnostic character: '{char}'"

        # Explicit check for specific problematic keys (A, Z, Q, W, M)
        # Even if they are standard A-Z, they change position on keyboard layouts.
        if char.upper() in {"A", "Z", "Q", "W", "M"}:
            return False, f"Contains layout-shifting letter: '{char}'"

    return True, "The phrase is fully keyboard-agnostic."


def main() -> None:
    """
    Main entry point for the agnostic check utility.
    """
    # Allow command line arguments or secure hidden input
    if len(sys.argv) > 1:
        phrase: str = " ".join(sys.argv[1:])
    else:
        phrase = getpass.getpass("Enter a phrase to check (input hidden): ")

    if not phrase.strip():
        print("Error: Input cannot be empty.")
        sys.exit(1)

    is_ok, message = is_agnostic(phrase)

    status: str = "PASS" if is_ok else "FAIL"
    print(f"[{status}] {message}")

    sys.exit(0 if is_ok else 1)


if __name__ == "__main__":
    main()
