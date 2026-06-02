import unittest

from helpers import run_capture, lines
from lithe import run_source
from lithe.errors import RuntimeError_, LitheError


class ArithmeticTest(unittest.TestCase):
    def test_basic_math(self):
        self.assertEqual(run_capture("print(1 + 2 * 3);"), "7\n")

    def test_precedence_and_grouping(self):
        self.assertEqual(run_capture("print((1 + 2) * 3);"), "9\n")

    def test_float_prints_as_int_when_whole(self):
        self.assertEqual(run_capture("print(10 / 2);"), "5\n")

    def test_float_keeps_fraction(self):
        self.assertEqual(run_capture("print(7 / 2);"), "3.5\n")

    def test_modulo(self):
        self.assertEqual(run_capture("print(17 % 5);"), "2\n")

    def test_division_by_zero(self):
        with self.assertRaises(RuntimeError_):
            run_source("print(1 / 0);")

    def test_unary_negation(self):
        self.assertEqual(run_capture("print(-(3 + 4));"), "-7\n")


class StringTest(unittest.TestCase):
    def test_concatenation(self):
        self.assertEqual(run_capture('print("foo" + "bar");'), "foobar\n")

    def test_indexing(self):
        self.assertEqual(run_capture('print("hello"[1]);'), "e\n")

    def test_negative_index(self):
        self.assertEqual(run_capture('print("hello"[-1]);'), "o\n")

    def test_number_plus_string_errors(self):
        with self.assertRaises(RuntimeError_):
            run_source('print(1 + "x");')


class ControlFlowTest(unittest.TestCase):
    def test_if_true_branch(self):
        self.assertEqual(run_capture("if (1 < 2) { print(1); } else { print(2); }"), "1\n")

    def test_if_false_branch(self):
        self.assertEqual(run_capture("if (1 > 2) { print(1); } else { print(2); }"), "2\n")

    def test_while_loop(self):
        src = "let i = 0; while (i < 3) { print(i); i = i + 1; }"
        self.assertEqual(lines(src), ["0", "1", "2"])

    def test_for_in_range(self):
        self.assertEqual(lines("for x in range(0, 3) { print(x); }"), ["0", "1", "2"])

    def test_for_in_list(self):
        self.assertEqual(lines("for x in [10, 20, 30] { print(x); }"), ["10", "20", "30"])

    def test_logical_short_circuit_or(self):
        # right side must not run (would be undefined var) because left is truthy
        self.assertEqual(run_capture("print(true or undefined_thing);"), "true\n")

    def test_logical_short_circuit_and(self):
        self.assertEqual(run_capture("print(false and undefined_thing);"), "false\n")


class FunctionTest(unittest.TestCase):
    def test_simple_function(self):
        src = "fn add(a, b) { return a + b; } print(add(3, 4));"
        self.assertEqual(run_capture(src), "7\n")

    def test_recursion(self):
        src = """
        fn fact(n) {
          if (n <= 1) { return 1; }
          return n * fact(n - 1);
        }
        print(fact(5));
        """
        self.assertEqual(run_capture(src), "120\n")

    def test_implicit_nil_return(self):
        src = "fn noop() { } print(noop());"
        self.assertEqual(run_capture(src), "nil\n")

    def test_arity_mismatch_errors(self):
        with self.assertRaises(RuntimeError_):
            run_source("fn f(a) { return a; } f(1, 2);")

    def test_closure_captures_and_mutates(self):
        src = """
        fn makeCounter() {
          let count = 0;
          return fn() { count = count + 1; return count; };
        }
        let c = makeCounter();
        print(c()); print(c()); print(c());
        """
        self.assertEqual(lines(src), ["1", "2", "3"])

    def test_closures_are_independent(self):
        src = """
        fn makeCounter() {
          let count = 0;
          return fn() { count = count + 1; return count; };
        }
        let a = makeCounter();
        let b = makeCounter();
        print(a()); print(a()); print(b());
        """
        self.assertEqual(lines(src), ["1", "2", "1"])

    def test_first_class_function_argument(self):
        src = """
        fn apply(f, x) { return f(x); }
        print(apply(fn(n) { return n * n; }, 6));
        """
        self.assertEqual(run_capture(src), "36\n")


class ListTest(unittest.TestCase):
    def test_literal_and_index(self):
        self.assertEqual(run_capture("let xs = [1, 2, 3]; print(xs[1]);"), "2\n")

    def test_index_assignment(self):
        self.assertEqual(run_capture("let xs = [1, 2, 3]; xs[0] = 99; print(xs[0]);"), "99\n")

    def test_concatenation(self):
        self.assertEqual(run_capture("print([1, 2] + [3, 4]);"), "[1, 2, 3, 4]\n")

    def test_push_and_len(self):
        src = "let xs = []; push(xs, 1); push(xs, 2); print(len(xs));"
        self.assertEqual(run_capture(src), "2\n")

    def test_out_of_range_errors(self):
        with self.assertRaises(RuntimeError_):
            run_source("let xs = [1]; print(xs[5]);")

    def test_nested_list_printing(self):
        self.assertEqual(run_capture('print([1, "a", [2, 3]]);'), '[1, "a", [2, 3]]\n')


class BuiltinTest(unittest.TestCase):
    def test_len_string(self):
        self.assertEqual(run_capture('print(len("hello"));'), "5\n")

    def test_type(self):
        src = 'print(type(1)); print(type("x")); print(type(true)); print(type(nil)); print(type([1]));'
        self.assertEqual(lines(src), ["number", "string", "bool", "nil", "list"])

    def test_str_and_num_roundtrip(self):
        self.assertEqual(run_capture('print(num("42") + 1);'), "43\n")
        self.assertEqual(run_capture("print(str(42) + \"!\");"), "42!\n")

    def test_abs(self):
        self.assertEqual(run_capture("print(abs(-5));"), "5\n")


class EqualityTest(unittest.TestCase):
    def test_equal_numbers(self):
        self.assertEqual(run_capture("print(1 == 1);"), "true\n")

    def test_cross_type_inequality(self):
        # 1 (number) must not equal "1" (string)
        self.assertEqual(run_capture('print(1 == "1");'), "false\n")

    def test_bool_not_equal_number(self):
        self.assertEqual(run_capture("print(true == 1);"), "false\n")


class ErrorReportingTest(unittest.TestCase):
    def test_undefined_variable_has_line(self):
        try:
            run_source("print(1);\nprint(missing);")
        except LitheError as e:
            self.assertEqual(e.line, 2)
        else:
            self.fail("expected a LitheError")


if __name__ == "__main__":
    unittest.main()
