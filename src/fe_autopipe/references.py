"""Analytical and benchmark reference values, each with its source.

Units are N, mm and MPa throughout.
"""

import math

SHEAR_CORRECTION_RECTANGLE = 5.0 / 6.0

LE1_SIGMA_YY_D_MPA = 92.7
"""sigma_yy at point D of the NAFEMS LE1 elliptic membrane.

Source: NAFEMS, *The Standard NAFEMS Benchmarks*, test LE1.
"""

KIRSCH_KT = 3.0
"""Peak stress factor at a circular hole in an infinite plate under uniaxial tension (Kirsch)."""


def shear_modulus(E_MPa: float, nu: float) -> float:
    """Isotropic shear modulus G = E / (2 (1 + nu))."""
    return E_MPa / (2.0 * (1.0 + nu))


def rectangle_second_moment(width_mm: float, height_mm: float) -> float:
    """Second moment of area b h^3 / 12 of a rectangle bending in its height direction, mm^4."""
    return width_mm * height_mm**3 / 12.0


def euler_bernoulli_tip_deflection(P_N: float, L_mm: float, E_MPa: float, I_mm4: float) -> float:
    """Tip deflection P L^3 / (3 E I) of an end-loaded cantilever, mm (no shear deformation)."""
    return P_N * L_mm**3 / (3.0 * E_MPa * I_mm4)


def timoshenko_tip_deflection(
    P_N: float, L_mm: float, H_mm: float, t_mm: float, E_MPa: float, nu: float
) -> float:
    """Tip deflection of an end-loaded rectangular cantilever including shear, mm.

    delta = P L^3 / (3 E I) + P L / (kappa G A) with kappa = 5/6 (Timoshenko beam theory).
    """
    bending = euler_bernoulli_tip_deflection(P_N, L_mm, E_MPa, rectangle_second_moment(t_mm, H_mm))
    shear = P_N * L_mm / (SHEAR_CORRECTION_RECTANGLE * shear_modulus(E_MPa, nu) * H_mm * t_mm)
    return bending + shear


def kirsch_hoop_stress(sigma_MPa: float, theta_rad: float) -> float:
    """Hoop stress at the edge of a circular hole in an infinite plate (Kirsch, 1898).

    theta is measured from the loading direction.
    """
    return sigma_MPa * (1.0 - 2.0 * math.cos(2.0 * theta_rad))


def heywood_kt_net(d_over_W: float) -> float:
    """Net-section Kt of a finite-width plate with a central circular hole.

    Heywood's empirical fit Kt = 2 + (1 - d/W)^3; see Pilkey, *Peterson's Stress
    Concentration Factors*. Not an exact solution.
    """
    if not 0.0 <= d_over_W < 1.0:
        raise ValueError(f"d/W must be in [0, 1), got {d_over_W}")
    return 2.0 + (1.0 - d_over_W) ** 3
