"""Run every program in examples/ and check its output.

Doubles as an end-to-end regression test and as a guarantee that the snippets
shown in the README actually work.
"""

import os
import unittest

from helpers import lines

EXAMPLES = os.path.join(os.path.dirname(os.path.dirname(__file__)), "examples")


def run_example(name):
    with open(os.path.join(EXAMPLES, name), encoding="utf-8") as f:
        return lines(f.read())


class ExamplesTest(unittest.TestCase):
    def test_fib(self):
        self.assertEqual(
            run_example("fib.li"),
            ["0", "1", "1", "2", "3", "5", "8", "13",
             "21", "34", "55", "89", "144", "233", "377"],
        )

    def test_fizzbuzz(self):
        out = run_example("fizzbuzz.li")
        self.assertEqual(len(out), 20)
        self.assertEqual(out[0], "1")
        self.assertEqual(out[2], "Fizz")
        self.assertEqual(out[4], "Buzz")
        self.assertEqual(out[14], "FizzBuzz")

    def test_closures(self):
        self.assertEqual(run_example("closures.li"), ["1", "2", "3", "1"])

    def test_quicksort(self):
        self.assertEqual(run_example("quicksort.li"),
                         ["[1, 2, 3, 4, 5, 6, 7, 8, 9]"])

    def test_higher_order(self):
        self.assertEqual(
            run_example("higher_order.li"),
            ["[1, 4, 9, 16, 25, 36, 49, 64, 81, 100]", "[2, 4, 6, 8, 10]"],
        )


if __name__ == "__main__":
    unittest.main()
