"""Recalculate the two rounding orders using only the transcribed series."""
from csv import DictReader
from decimal import Decimal as D, ROUND_HALF_UP, localcontext
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "replication"


def rows(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as file:
        return list(DictReader(file))


def nearest(x):
    return int(x + F(1, 2))


def ordinary():
    observations = rows("ordinary.csv")
    years = rows("history.csv")
    assert len(observations) == 25 and len(years) == 24
    gaps = []
    for march, (old, new, row) in enumerate(zip(observations, observations[1:], years), 2002):
        assert int(row["march"]) == int(new["october"]) + 1 == int(old["october"]) + 2 == march
        growth = 1000 * (F(new["level"]) / F(old["level"]) - 1)  # tenths of a point
        assert growth >= 0 and nearest(growth) == 10 * F(new["published_pct"])
        first = min(70, nearest(F(3, 5) * nearest(growth)))
        last = min(70, nearest(F(3, 5) * growth))
        assert first == 10 * F(new["following_march_pct"]) == 10 * F(row["board_pct"])
        assert first == 10 * F(row["growth_first_pct"])
        assert last == 10 * F(row["scale_first_pct"])
        if first != last:
            gaps.append((march, first, last))
    assert gaps == [(2014, 10, 9), (2016, 16, 15), (2017, 22, 21)]
    print("24 ordinary increases. Rounding growth first matches 24 and scaling first matches 21.")


def gap():
    levels = {(int(r["year"]), r["period"]): D(r["value"]) for r in rows("prices.csv")
              if r["series"] == "CUURS49BSA0"}
    assert (2025, "M10") not in levels
    start, august, december, finish = (levels[t] for t in
                                      [(2024, "M10"), (2025, "M08"), (2025, "M12"), (2026, "M10")])
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 55, ROUND_HALF_UP

        def amounts(middle, early):
            rent, values = D(1000), []
            for before, after in ((start, middle), (middle, finish)):
                pct = (after / before - 1) * 100
                if early:
                    pct = pct.quantize(D("0.1"))
                rate = min(7, (D("0.6") * pct).quantize(D("0.1")))
                rent = (rent * (1 + rate / 100)).quantize(D("0.01"))
                values.append(rent)
            return values

        mean = (august * december).sqrt()
        assert amounts(mean, True) == [D(1016), D("1039.37")]
        assert amounts(december, True) == [D(1016), D("1038.35")]
        assert amounts(mean, False)[1] == amounts(december, False)[1] == D("1038.35")
    print("Two full increases with cent rounding. The conditional difference is $1.02 or $0.00.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable Python assertions.")
    ordinary()
    gap()
