import numpy as np
import pytest

from services.ahp_engine import AHPEngine
from services.consistency import ConsistencyChecker, RANDOM_INDEX


def consistent_matrix(weights):
    """A perfectly consistent pairwise matrix: a_ij = w_i / w_j."""
    w = np.asarray(weights, dtype=float)
    return w[:, None] / w[None, :]


@pytest.fixture
def engine():
    return AHPEngine()


@pytest.fixture
def checker():
    return ConsistencyChecker()


class TestNormalization:
    def test_columns_sum_to_one(self, engine):
        matrix = np.array([[1, 3, 5], [1 / 3, 1, 2], [1 / 5, 1 / 2, 1]])
        normalized, _ = engine.normalize_matrix(matrix)
        np.testing.assert_allclose(normalized.sum(axis=0), np.ones(3))

    def test_priority_vector_sums_to_one(self, engine):
        matrix = np.array([[1, 3, 5], [1 / 3, 1, 2], [1 / 5, 1 / 2, 1]])
        _, priorities = engine.normalize_matrix(matrix)
        assert priorities.sum() == pytest.approx(1.0)

    def test_recovers_true_weights_from_consistent_matrix(self, engine):
        weights = [0.5, 0.3, 0.2]
        _, priorities = engine.normalize_matrix(consistent_matrix(weights))
        np.testing.assert_allclose(priorities, weights)

    def test_identity_matrix_gives_equal_weights(self, engine):
        _, priorities = engine.normalize_matrix(np.ones((4, 4)))
        np.testing.assert_allclose(priorities, [0.25] * 4)

    def test_does_not_divide_by_zero(self, engine):
        normalized, _ = engine.normalize_matrix(np.zeros((2, 2)))
        assert np.isfinite(normalized).all()


class TestConsistency:
    def test_consistent_matrix_has_zero_cr(self, engine, checker):
        matrix = consistent_matrix([0.6, 0.25, 0.1, 0.05])
        _, pv = engine.normalize_matrix(matrix)
        ci, cr, lambda_max = checker.compute_cr(matrix, pv)
        assert lambda_max == pytest.approx(4.0)
        assert ci == pytest.approx(0.0, abs=1e-9)
        assert cr == pytest.approx(0.0, abs=1e-9)
        assert checker.is_consistent(cr)

    def test_contradictory_judgements_are_flagged(self, engine, checker):
        # A > B, B > C, but C > A: a circular preference
        matrix = np.array([
            [1, 5, 1 / 5],
            [1 / 5, 1, 5],
            [5, 1 / 5, 1],
        ])
        _, pv = engine.normalize_matrix(matrix)
        _, cr, _ = checker.compute_cr(matrix, pv)
        assert cr > 0.10
        assert not checker.is_consistent(cr)

    def test_saaty_textbook_example_is_acceptable(self, engine, checker):
        matrix = np.array([[1, 3, 5], [1 / 3, 1, 3], [1 / 5, 1 / 3, 1]])
        _, pv = engine.normalize_matrix(matrix)
        _, cr, _ = checker.compute_cr(matrix, pv)
        assert 0 < cr < 0.10

    def test_two_by_two_is_always_consistent(self, checker):
        matrix = np.array([[1, 7], [1 / 7, 1]])
        _, cr, _ = checker.compute_cr(matrix, np.array([0.875, 0.125]))
        assert cr == 0.0

    @pytest.mark.parametrize("n,expected", [(3, 0.58), (4, 0.90), (5, 1.12), (10, 1.49)])
    def test_random_index_table(self, n, expected):
        assert RANDOM_INDEX[n] == expected

    def test_ci_formula(self, checker):
        assert checker.compute_ci(lambda_max=3.1, n=3) == pytest.approx(0.05)
        assert checker.compute_ci(lambda_max=1.0, n=1) == 0.0


class TestRanking:
    def test_weighted_scores(self, engine):
        criteria_weights = np.array([0.7, 0.3])
        per_criterion = [np.array([0.8, 0.2]), np.array([0.1, 0.9])]
        scores = engine.compute_weighted_scores(criteria_weights, per_criterion)
        np.testing.assert_allclose(scores, [0.59, 0.41])

    def test_rank_order_and_numbering(self, engine):
        ranking = engine.rank_alternatives(["A", "B", "C"], np.array([0.2, 0.5, 0.3]))
        assert [(rank, name) for rank, name, _ in ranking] == [(1, "B"), (2, "C"), (3, "A")]


class TestFullAHP:
    def test_choosing_a_job(self, engine):
        criteria = ["Salary", "Growth"]
        alternatives = ["Startup", "Big Corp"]
        criteria_matrix = np.array([[1, 3], [1 / 3, 1]])  # Salary matters 3x more
        alt_matrices = {
            "Salary": np.array([[1, 1 / 4], [4, 1]]),  # Big Corp pays far better
            "Growth": np.array([[1, 5], [1 / 5, 1]]),  # Startup offers more growth
        }

        results = engine.run_full_ahp(criteria, alternatives, criteria_matrix, alt_matrices)

        assert results["errors"] == []
        assert results["ranking"][0][1] == "Big Corp"
        assert results["weighted_scores"].sum() == pytest.approx(1.0)
        assert set(results["alt_consistencies"]) == {"Salary", "Growth"}

    def test_reports_missing_matrices(self, engine):
        results = engine.run_full_ahp(
            ["Cost", "Quality"], ["A", "B"],
            np.ones((2, 2)),
            {"Cost": np.ones((2, 2))},
        )
        assert results["errors"] == ["Missing matrix for criterion: Quality"]
