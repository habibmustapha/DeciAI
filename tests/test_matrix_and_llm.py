from unittest.mock import patch

import numpy as np
import pytest
import requests

from model.matrix_model import MatrixModel
from services import llm_service
from services.llm_service import LLMService, generate_criteria, parse_criteria


class TestMatrixModel:
    def test_starts_as_identity_of_ones(self):
        m = MatrixModel(["A", "B", "C"])
        np.testing.assert_array_equal(m.to_numpy(), np.ones((3, 3)))

    def test_setting_a_value_fills_the_reciprocal(self):
        m = MatrixModel(["A", "B"])
        m.set_value(0, 1, 4)
        assert m.get_value(0, 1) == 4
        assert m.get_value(1, 0) == pytest.approx(0.25)

    def test_to_numpy_returns_a_copy(self):
        m = MatrixModel(["A", "B"])
        arr = m.to_numpy()
        arr[0, 1] = 99
        assert m.get_value(0, 1) == 1


class TestParseCriteria:
    def test_python_list_reply(self):
        assert parse_criteria('["Cost", "Quality", "Delivery Time"]') == ["Cost", "Quality", "Delivery Time"]

    def test_list_surrounded_by_chatter(self):
        reply = 'Sure! Here are the criteria:\n["Salary", "Location"]\nGood luck!'
        assert parse_criteria(reply) == ["Salary", "Location"]

    def test_numbered_and_bulleted_lines(self):
        assert parse_criteria("1. Salary\n2) Location\n- Growth\n• Culture") == [
            "Salary", "Location", "Growth", "Culture",
        ]

    def test_removes_duplicates_case_insensitively(self):
        assert parse_criteria('["Cost", "cost", "Quality"]') == ["Cost", "Quality"]

    def test_respects_the_limit(self):
        assert len(parse_criteria(str([f"C{i}" for i in range(20)]), limit=5)) == 5

    def test_never_executes_model_output(self, tmp_path):
        marker = tmp_path / "pwned"
        payload = f'[__import__("pathlib").Path(r"{marker}").touch()]'
        parse_criteria(payload)
        assert not marker.exists()

    def test_empty_reply(self):
        assert parse_criteria("") == []


class TestOllamaCalls:
    def test_connection_error_returns_a_readable_message(self):
        with patch.object(llm_service.requests, "post", side_effect=requests.exceptions.ConnectionError):
            reply = LLMService()._call_ollama("hello")
        assert reply.startswith("[ERROR] Cannot connect to Ollama")

    def test_generate_criteria_raises_when_ollama_is_down(self):
        with patch.object(llm_service.requests, "post", side_effect=requests.exceptions.ConnectionError):
            with pytest.raises(RuntimeError, match="Cannot connect to Ollama"):
                generate_criteria("Choose a laptop")

    def test_generate_criteria_parses_the_model_reply(self):
        class FakeResponse:
            def raise_for_status(self):
                pass

            def json(self):
                return {"response": '["Price", "Battery Life", "Weight"]'}

        with patch.object(llm_service.requests, "post", return_value=FakeResponse()) as post:
            criteria = LLMService().generate_criteria("Choose a laptop", 3)

        assert criteria == ["Price", "Battery Life", "Weight"]
        assert post.call_args.kwargs["json"]["model"] == llm_service.MODEL
