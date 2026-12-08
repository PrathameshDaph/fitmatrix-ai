import math


def divisibility(a, b):
    return b != 0 and a % b == 0


def division_algorithm(a, b):
    if b == 0:
        raise ZeroDivisionError
    q, r = divmod(a, abs(b))
    return (q if b > 0 else -q), r


def gcd(a, b):
    return math.gcd(a, b)


def extended_gcd(a, b):
    if b == 0:
        return (abs(a), 1 if a >= 0 else -1, 0)
    g, x, y = extended_gcd(b, a % b)
    return g, y, x - (a // b) * y


def mod(a, m):
    if m <= 0:
        raise ValueError("modulus must be positive")
    return a % m


def congruent(a, b, m):
    return m > 0 and (a - b) % m == 0


def modular_inverse(a, m):
    if m <= 0:
        raise ValueError("modulus must be positive")
    g, x, _ = extended_gcd(a, m)
    if g != 1:
        raise ValueError("Inverse does not exist")
    return x % m


def fermat_little(a, p):
    if p < 2:
        raise ValueError("p must be prime")
    if any(p % d == 0 for d in range(2, int(p ** 0.5) + 1)):
        raise ValueError("p must be prime")
    return pow(a, p, p)


def phi(n):
    if n < 1:
        raise ValueError("n must be positive")
    result = n
    p = 2
    m = n
    while p * p <= m:
        if m % p == 0:
            while m % p == 0:
                m //= p
            result -= result // p
        p += 1
    if m > 1:
        result -= result // m
    return result


def chinese_remainder(congruences):
    x, modulus = 0, 1
    for residue, m in congruences:
        if m <= 0:
            raise ValueError("moduli must be positive")
        g = gcd(modulus, m)
        if (residue - x) % g:
            raise ValueError("Inconsistent congruences")
        step = ((residue - x) // g * modular_inverse(modulus // g, m // g)) % (m // g)
        x += modulus * step
        modulus *= m // g
        x %= modulus
    return x, modulus


def analyze_training_cycle_schedule(
    strength_period=3,
    mobility_period=4,
    strength_offset=1,
    mobility_offset=2,
    day_number=14,
):
    """Apply GCD, Extended Euclidean, modular inverse, congruences, and CRT to recurring training cycles."""
    strength_period = max(1, int(strength_period))
    mobility_period = max(1, int(mobility_period))
    day_number = max(0, int(day_number))

    g, bezout_x, bezout_y = extended_gcd(strength_period, mobility_period)
    lcm_days = (strength_period * mobility_period) // g

    # Congruence check for today's training slot
    is_strength_day = congruent(day_number, strength_offset, strength_period)
    is_mobility_day = congruent(day_number, mobility_offset, mobility_period)

    # Modular inverse (only exists if coprime)
    inv_info = {}
    if g == 1 and mobility_period > 1:
        inv_val = modular_inverse(strength_period, mobility_period)
        inv_info = {
            "exists": True,
            "inverse": inv_val,
            "explanation": f"{strength_period}⁻¹ ≡ {inv_val} (mod {mobility_period}) allows solving phase shifts in rotating splits.",
        }
    else:
        inv_info = {
            "exists": False,
            "inverse": None,
            "explanation": f"gcd({strength_period}, {mobility_period}) = {g} ≠ 1, so no modular inverse exists; cycles overlap with period LCM = {lcm_days} days.",
        }

    # Chinese Remainder Theorem: next day x where strength & mobility cycles align
    try:
        crt_day, crt_mod = chinese_remainder([(strength_offset, strength_period), (mobility_offset, mobility_period)])
        crt_result = {
            "consistent": True,
            "first_aligned_day": crt_day,
            "combined_period": crt_mod,
            "upcoming_days": [crt_day + k * crt_mod for k in range(3)],
            "explanation": f"x ≡ {strength_offset} (mod {strength_period}) and x ≡ {mobility_offset} (mod {mobility_period}) resolves to x ≡ {crt_day} (mod {crt_mod}).",
        }
    except ValueError as exc:
        crt_result = {
            "consistent": False,
            "first_aligned_day": None,
            "combined_period": lcm_days,
            "upcoming_days": [],
            "explanation": f"Cycles never coincide with these offsets ({exc}).",
        }

    # Generate a 14-day illustrative periodic schedule
    schedule_preview = []
    for d in range(1, 15):
        tags = []
        if congruent(d, strength_offset, strength_period):
            tags.append("Primary Training")
        if congruent(d, mobility_offset, mobility_period):
            tags.append("Mobility / Recovery")
        if not tags:
            tags.append("Light Walk / Rest")
        schedule_preview.append({"day": d, "focus": " + ".join(tags)})

    return {
        "strength_period": strength_period,
        "mobility_period": mobility_period,
        "day_number": day_number,
        "gcd": g,
        "lcm": lcm_days,
        "extended_euclid": {
            "a": strength_period,
            "b": mobility_period,
            "gcd": g,
            "x": bezout_x,
            "y": bezout_y,
            "identity": f"{strength_period}({bezout_x}) + {mobility_period}({bezout_y}) = {g}",
        },
        "congruence_today": {
            "day": day_number,
            "is_primary_day": is_strength_day,
            "is_mobility_day": is_mobility_day,
        },
        "modular_inverse": inv_info,
        "crt": crt_result,
        "schedule_preview": schedule_preview,
    }
