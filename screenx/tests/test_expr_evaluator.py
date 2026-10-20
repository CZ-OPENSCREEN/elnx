import unittest
import numpy as np
from screenx.expr_evaluator import run


class TestExprEvaluator(unittest.TestCase):
    def test_basic_operations(self):
        self.assertEqual(run("2 + 3").tolist(), 5)
        self.assertEqual(run("4 * 5").tolist(), 20)
        self.assertEqual(run("10 - 3").tolist(), 7)
        self.assertEqual(run("8 / 2").tolist(), 4.0)

    def test_operator_precedence(self):
        self.assertEqual(run("2 + 3 * 4").tolist(), 14)
        self.assertEqual(run("3 * 4 + 2").tolist(), 14)
        self.assertEqual(run("(2 + 3) * 4").tolist(), 20)
        self.assertEqual(run("2 ** 3 ** 2").tolist(), 512)
        self.assertEqual(run("2 + 2 ^ 3 * 2").tolist(), 18)
        self.assertEqual(run("-2 ** 2").tolist(), -4)  # Should be -(2**2) = -4
        self.assertEqual(run("(-2) ** 2").tolist(), 4)

    def test_variables(self):
        self.assertEqual(run("x + y", {"x": 10, "y": 20}).tolist(), 30)
        self.assertEqual(run("a + b", {"a": [1, 2, 3], "b": [4, 5, 6]}).tolist(), [5, 7, 9])

    def test_functions(self):
        self.assertEqual(run("abs(-5)").tolist(), 5)
        self.assertEqual(run("round(3.5)").tolist(), 4)
        self.assertEqual(run("roundNumber(3.14, 1)").tolist(), 3.1)
        self.assertEqual(run("clamp(5, 10, 20)").tolist(), 10)
        self.assertEqual(run("min(10, 20, 5)").tolist(), 5)
        self.assertEqual(run("abs(a)", {"a": [-1, 2]}).tolist(), [1, 2])
        self.assertEqual(run("min(a, b)", {"a": [1, 3], "b": [2, 0]}).tolist(), [1, 0])

    def test_errors(self):
        with self.assertRaises(ValueError):
            run("2 + ")
        with self.assertRaises(NameError):
            run("x + y", {"x": 10})
        with self.assertRaises(ValueError):
            run("2 + (3 * 4")
        with self.assertRaises(TypeError):
            run("abs(1, 2)")
        with self.assertRaises(NameError):
            run("unknown(5)")
        with self.assertRaises(ValueError):
            run("abs(5")
        with self.assertRaises(ValueError):
            run("2 + 1e")
        # Division by zero returns inf (NumPy default) instead of raising ZeroDivisionError
        self.assertTrue(np.isinf(run("1 / 0")))

    def test_mixed_scalar_array_operations(self):
        self.assertEqual(run("2 * a", {"a": [1, 2, 3]}).tolist(), [2, 4, 6])
        self.assertEqual(run("a + 1", {"a": [1, 2, 3]}).tolist(), [2, 3, 4])
        self.assertEqual(run("10 - a", {"a": [1, 2, 3]}).tolist(), [9, 8, 7])
        self.assertEqual(run("a / 2", {"a": [2, 4, 6]}).tolist(), [1, 2, 3])

    def test_array_broadcasting(self):
        # Different shaped arrays
        self.assertEqual(
            run("a + b", {"a": [1, 2, 3], "b": np.array([[10], [20]])}).tolist(),
            [[11, 12, 13], [21, 22, 23]],
        )

        # 3D array
        self.assertEqual(
            run("x * y", {"x": np.array([[[1, 2], [3, 4]]]), "y": [10, 100]}).tolist(),
            [[[10, 200], [30, 400]]],
        )

    def test_zero_division(self):
        self.assertTrue(np.isnan(run("0 / 0")))
        self.assertTrue(np.isinf(run("1 / 0")))

    def test_malformed_array(self):
        # Array literals are not supported in expressions, so these should raise ValueError
        with self.assertRaises(ValueError):
            run("[1,,2]")  # Double comma

        with self.assertRaises(ValueError):
            run("[1,2")  # Missing bracket

        with self.assertRaises(ValueError):
            run("[1,2,]")  # Trailing comma

        with self.assertRaises(ValueError):
            run("[[1,2],[3,4}]]")  # Mismatched brackets

    def test_unsupported_if_expression(self):
        with self.assertRaises(ValueError):
            run("1 if x else 2", {"x": 1})

    def test_keyword_arg_works(self):
        assert run("roundNumber(1.322, digits=1)") * 10 == 13
        assert run("clamp(0, max=100, min=10)") == 10
        assert run("clamp(0, min=10, max=100)") == 10
        assert run("add(a=10, b=100)", functions={"add": lambda a, b: a + b}) == 110

    def test_keyword_arg_duplicate(self):
        with self.assertRaises(ValueError):
            run("dbg(test=1, test=x)", {"x": 1})

    def test_keyword_arg_before_positional(self):
        with self.assertRaises(ValueError):
            run("dbg(test=1, x)", {"x": 1})

    def test_keyword_arg_not_supported(self):
        for fn in ["abs", "round", "ceil", "trunc", "sqrt", "log", "exp", "sign"]:
            with self.assertRaises(TypeError):
                run(fn + "(a=x)", {"x": 1})

    def test_keyword_arg_not_supported_min(self):
        with self.assertRaises(TypeError):
            run("min(1, a=3)")

if __name__ == "__main__":
    unittest.main()
