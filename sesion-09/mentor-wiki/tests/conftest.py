"""Las pruebas usan un modelo falso: sin cuota de Groq."""
import pytest

from mentor import cuota


@pytest.fixture(autouse=True)
def sin_cuota():
    cuota.CUOTA.limite = 10**9
