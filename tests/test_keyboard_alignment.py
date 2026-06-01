import unittest

from utils.keyboard_alignment import is_agnostic


class TestKeyboardAlignment(unittest.TestCase):
    """
    Unit tests for the keyboard alignment utility.
    """

    def test_valid_phrases(self):
        """Should pass for phrases using only permitted letters and spaces."""
        self.assertTrue(is_agnostic("bruits de fer")[0])
        self.assertTrue(is_agnostic("bright lights shine on the cold stone hills")[0])

    def test_forbidden_letters(self):
        """Should fail for letters that change position (A, Z, Q, W, M)."""
        for char in "AZQWM":
            with self.subTest(char=char):
                self.assertFalse(is_agnostic(f"test {char}")[0])

    def test_accents_and_ligatures(self):
        """Should fail for non-ASCII characters."""
        self.assertFalse(is_agnostic("cœur")[0])
        self.assertFalse(is_agnostic("été")[0])

    def test_digits_and_punctuation(self):
        """Should fail for digits and punctuation marks."""
        self.assertFalse(is_agnostic("123")[0])
        self.assertFalse(is_agnostic("hello!")[0])

    def test_empty_input(self):
        """Should fail for empty strings."""
        self.assertFalse(is_agnostic("")[0])


if __name__ == "__main__":
    unittest.main()
