"""Gemeinsame Fixtures: die Handinstanz und das Beispielnetz."""

import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np  # noqa: E402
import pytest  # noqa: E402

import sin_netz as N  # noqa: E402

# Handinstanz: Depot D mit drei Ästen D-A-B, D-C, D-E. Gewinne A 4, B 8, C 8, E 8 Euro. Halte A=0, B=1, C=2, E=3, Depot=4.
A, B, C_, E, D = 0, 1, 2, 3, 4


@pytest.fixture
def hand():
    return N.Netz(n=4, depot=D, nachbarn=[[B, D], [A], [D], [D], [A, C_, E]],
                  position=[(1, 0), (2, 0), (0, 1), (1, 2), (1, 1)], gewinn=np.array([4.0, 8.0, 8.0, 8.0]))


@pytest.fixture(scope="session")
def beispiel():
    return N.erzeuge(1)
