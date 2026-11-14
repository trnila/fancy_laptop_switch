#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# ///
from typing import NamedTuple


class SIUnit(float):
    unit: str = ""

    def __format__(self, spec: str) -> str:
        if spec and not spec.endswith("si"):
            return super().__format__(spec)
        prec = int(spec[:-2].lstrip(".") or 2)
        if self == 0:
            return f"0 {self.unit}".strip()
        sign, num = ("-" if self < 0 else ""), abs(float(self))
        for factor, p in [
            (1e9, "G"),
            (1e6, "M"),
            (1e3, "k"),
            (1.0, ""),
            (1e-3, "m"),
            (1e-6, "µ"),
            (1e-9, "n"),
            (1e-12, "p"),
        ]:
            if round(num / factor, prec) >= 1 or factor == 1e-12:
                val = f"{num / factor:.{prec}f}".rstrip("0").rstrip(".")
                return f"{sign}{val}{p}{self.unit}".strip()
        return str(float(self))


class Ohm(SIUnit):
    unit = "Ω"


class Volt(SIUnit):
    unit = "V"


class Amp(SIUnit):
    unit = "A"


class Henry(SIUnit):
    unit = "H"


class Farad(SIUnit):
    unit = "F"


class Hertz(SIUnit):
    unit = "Hz"


KIND = 0.30  # inductor ripple / IOUT
VOUT_RIPPLE = 0.03  # allowed capacitive ripple, V
VOUT_TRANSIENT = 0.05  # allowed load-step undershoot/overshoot, V
VREF = Volt(0.6)

E24 = (
    10,
    11,
    12,
    13,
    15,
    16,
    18,
    20,
    22,
    24,
    27,
    30,
    33,
    36,
    39,
    43,
    47,
    51,
    56,
    62,
    68,
    75,
    82,
    91,
)
standard_uH = (1.0, 1.5, 2.2, 3.3, 4.7, 5.6, 6.8, 8.2, 10, 12, 15, 22, 33, 47)


class FeedbackResistors(NamedTuple):
    R_fbt: Ohm
    R_fbb: Ohm

    @property
    def v_out(self) -> Volt:
        return Volt(VREF * (1 + self.R_fbt / self.R_fbb))


def e24_values() -> list[Ohm]:
    return [Ohm(m * 10**d) for d in range(7) for m in E24]


def find_R_fbt(V_out: Volt, R_fbb: Ohm) -> FeedbackResistors:
    calc_R_fbt = lambda r: (V_out - VREF) * r / VREF
    # find best match
    R_fbt = min(e24_values(), key=lambda r: abs(r - calc_R_fbt(R_fbb)))
    return FeedbackResistors(R_fbt=Ohm(R_fbt), R_fbb=R_fbb)


def find_feedback(V_out: Volt) -> list[FeedbackResistors]:
    best_vout_diff = float("inf")
    best_resistors = []
    for R_fbb in e24_values():
        candidate = find_R_fbt(V_out, R_fbb)
        diff = abs(candidate.v_out - V_out)
        if diff <= best_vout_diff:
            if diff < best_vout_diff:
                best_resistors.clear()
            best_vout_diff = diff
            best_resistors.append(candidate)
    return best_resistors


def calc_step_down(V_in: Volt, V_out: Volt, I_out: Amp, f_sw: Hertz):
    print("=" * 10, f"{V_in} -> {V_out}", "=" * 10)
    L_min = Henry(((V_in - V_out) / (I_out * KIND)) * V_out / (V_in * f_sw))
    # round UP to a commonly available value.
    L = next((Henry(x * 1e-6) for x in standard_uH if x * 1e-6 >= L_min), L_min)

    # delta I_L
    ripple = Amp(V_out * (V_in - V_out) / (V_in * L * f_sw))
    peak = Amp(I_out + ripple / 2)
    irms = Amp((I_out**2 + ripple**2 / 12) ** 0.5)

    cout_ripple = Farad(ripple / (8 * f_sw * VOUT_RIPPLE))
    cout_step = Farad(4 * I_out / (f_sw * VOUT_TRANSIENT))
    cout_min = Farad(max(cout_ripple, cout_step))
    esr_max = Ohm(VOUT_RIPPLE / ripple)

    print("PARAMETERS")
    print(f"VIN={V_in}")
    print(f"VOUT={V_out}")
    print(f"IOUT={I_out}")
    print(f"fSW={f_sw}")
    print()

    print("FEEDBACK")
    for feedback in find_feedback(V_out):
        print(f"RFBT={feedback.R_fbt}", end=" ")
        print(f"RFBB={feedback.R_fbb}", end=" ")
        print(f"VOUT={feedback.v_out}")
    print()

    print("INDUCTOR")
    print(f"LMIN={L_min}; choose L={L} µH")
    print(f"ΔIL={ripple} p-p")
    print(f"Ipeak={peak}")
    print(f"Irms={irms}")
    print()

    print("OUTPUT CAPACITOR")
    print(f"COUT >= {cout_min * 1e6:.1f} µF effective")
    print(f"ripple criterion: {cout_ripple * 1e6:.1f} µF")
    print(f"load-step criterion: {cout_step * 1e6:.1f} µF")
    print(f"ESR <= {esr_max * 1e3:.1f} mΩ")
    print()


calc_step_down(V_in=Volt(21), V_out=Volt(12), I_out=Amp(3), f_sw=Hertz(1.1e6))
calc_step_down(V_in=Volt(21), V_out=Volt(3.3), I_out=Amp(0.8), f_sw=Hertz(1.1e6))
