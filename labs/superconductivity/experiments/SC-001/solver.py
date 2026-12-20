"""Single-layer cylindrical Ettingshausen cooler; all quantities in SI."""
import json
from math import log, pi, isfinite

RHO, K, N, B0, R0, TH = 2.5e-5, 6.2, 35e-6, 12.6, .02, 300.
ALPHAS, LOADS = (1.5, 2.5, 3.5), (0., 100., 250.)
FIG2_SQUARES = dict(zip(ALPHAS, (.16592, .10771, .07860)))

def solve(alpha, load, steps, field_override=None):
    if not (isfinite(alpha) and 1.5 <= alpha <= 3.5
            and isfinite(load) and 0 <= load <= 250
            and isinstance(steps, int) and steps >= 32):
        raise ValueError("outside the SC-001 model grid bounds")
    radius = alpha * R0
    step = (radius - R0) / steps
    gamma = (alpha**2 - 1)/(2*log(alpha)) - 1
    a = N * B0 * R0

    def rhs(r, t, q, field):
        nb = a/r
        denominator = K*(nb**2*t/(RHO*K) - 1)
        if denominator >= 0:
            raise ValueError("local ZT >= 1")
        dt = (q/(2*pi*r) - nb*t*field/RHO)/denominator
        dq = 2*pi*r*field*(field + nb*dt)/RHO
        return dt, dq

    def shoot(t0):
        field = N*B0*t0/(R0*gamma) if field_override is None else field_override
        t, q = t0, load
        for i in range(steps):
            r = R0 + i*step
            t1, q1 = rhs(r, t, q, field)
            t2, q2 = rhs(r+step/2, t+step*t1/2, q+step*q1/2, field)
            t3, q3 = rhs(r+step/2, t+step*t2/2, q+step*q2/2, field)
            t4, q4 = rhs(r+step, t+step*t3, q+step*q3, field)
            t += step*(t1+2*t2+2*t3+t4)/6
            q += step*(q1+2*q2+2*q3+q4)/6
        return t, q, field

    lo, hi = 200., 330.
    if not shoot(lo)[0] <= TH <= shoot(hi)[0]:
        raise ValueError("boundary temperature is not bracketed")
    for _ in range(50):
        mid = (lo+hi)/2
        if shoot(mid)[0] > TH:
            hi = mid
        else:
            lo = mid

    cold = (lo+hi)/2
    hot, q_out, field = shoot(cold)
    # Independent analytic integral of Eq. (2), using prescribed TH, not hot.
    ohmic_current = pi*(radius**2-R0**2)*field/RHO
    transverse_current = 2*pi*a*(TH-cold)/RHO
    power = field*(ohmic_current+transverse_current)
    return dict(alpha=alpha, load_w_m=load, cold_k=cold, drop_k=TH-cold,
                relative_drop=(TH-cold)/cold, hot_k=hot,
                field_v_m=field, ohmic_current_a=ohmic_current,
                transverse_current_a=transverse_current, shell_w_m=power,
                hot_w_m=q_out, cop=(load/power if power > 0 else None),
                balance_residual_w_m=q_out-load-power)

def optimum(alpha, load, steps):
    # Bounded search around Eq. (5), not a global material/geometry optimizer.
    anchor = solve(alpha, load, steps)["field_v_m"]
    lo, hi = .6*anchor, 1.4*anchor
    for _ in range(44):
        x, y = (2*lo+hi)/3, (lo+2*hi)/3
        if solve(alpha, load, steps, x)["cold_k"] < solve(alpha, load, steps, y)["cold_k"]:
            hi = y
        else:
            lo = x
    return solve(alpha, load, steps, (lo+hi)/2)

def target_low_branch(alpha, load, target, steps):
    lo, hi = 0., optimum(alpha, load, steps)["field_v_m"]
    if not solve(alpha, load, steps, lo)["cold_k"] >= target >= solve(alpha, load, steps, hi)["cold_k"]:
        raise ValueError("target is not bracketed on the low-field branch")
    for _ in range(44):
        mid = (lo+hi)/2
        if solve(alpha, load, steps, mid)["cold_k"] > target:
            lo = mid
        else:
            hi = mid
    return solve(alpha, load, steps, (lo+hi)/2)

def study():
    return dict(
        equation_5=[solve(a, q, 256) for a in ALPHAS for q in LOADS],
        figure_2=[dict(alpha=a, digitized_ratio=y, computed_ratio=optimum(a,0.,256)['relative_drop']) for a,y in FIG2_SQUARES.items()],
        numerical_optimum=[optimum(2.5,q,256) for q in (0.,100.)],
        target_275_k=target_low_branch(2.5,100.,275.,256),
    )

if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
