"""The reference formulas against values worked out by hand."""

import math

import pytest

from fe_autopipe import references as ref

E, NU = 210_000.0, 0.3


def test_shear_modulus():
    assert ref.shear_modulus(E, NU) == pytest.approx(80_769.23, abs=0.01)


def test_cantilever_deflections():
    # L = 100, H = 10, t = 1, P = 10: I = 83.333 mm^4
    inertia = ref.rectangle_second_moment(1.0, 10.0)
    assert inertia == pytest.approx(83.3333, abs=1e-4)
    assert ref.euler_bernoulli_tip_deflection(10, 100, E, inertia) == pytest.approx(
        0.19048, abs=5e-6
    )
    assert ref.timoshenko_tip_deflection(10, 100, 10, 1, E, NU) == pytest.approx(0.19196, abs=5e-6)


@pytest.mark.parametrize("theta_deg, factor", [(90, 3.0), (0, -1.0), (45, 1.0)])
def test_kirsch_hoop_stress(theta_deg, factor):
    assert ref.kirsch_hoop_stress(100, math.radians(theta_deg)) == pytest.approx(100 * factor)


def test_heywood():
    assert ref.heywood_kt_net(0.0) == ref.KIRSCH_KT
    assert ref.heywood_kt_net(0.2) == pytest.approx(2.512)


@pytest.mark.parametrize("bad", [-0.1, 1.0])
def test_heywood_rejects_impossible_ratios(bad):
    with pytest.raises(ValueError, match="d/W"):
        ref.heywood_kt_net(bad)
