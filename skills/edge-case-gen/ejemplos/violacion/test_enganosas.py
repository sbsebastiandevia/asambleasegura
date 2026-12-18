"""Violaciones plantadas para validar edge-case-gen (E1, E2, E3)."""

from unittest.mock import MagicMock


def test_assert_trivial():
    assert True  # E1


def test_sin_assert():
    valor = 1 + 1  # E2: sin assert
    _ = valor


def test_solo_pass():
    pass  # E3


def test_mock_sin_verificar():
    m = MagicMock()
    m()  # E4 advertencia — tiene assert no trivial abajo para no duplicar E2
    assert m is not None
