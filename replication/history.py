"""Retrospective ordinary-October comparison. Use exact arithmetic for decisions."""
import csv
from fractions import Fraction as F
from io import StringIO
from math import floor, ceil
from pathlib import Path

import precision

ROOT = Path(__file__).resolve().parent
SHARE = F(3, 5)
HALF = F(1, 2)
CAP = 70                            # all internal rate codes in tenths of a point


def records(name):
    with (ROOT/name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def nearest(x):
    return floor(x+HALF)


def pct(code, places=1):
    # Round only for display, converting tenths of a percentage point to percent.
    unit = 10**places
    n = nearest(F(code)*unit/10)
    return f"{n//unit}.{n%unit:0{places}d}"


def band(g):
    """Growth-first minus scale-first, before either cap."""
    u = g % 5
    return int(HALF <= u < F(5, 6)) - int(F(25, 6) <= u < F(9, 2))


def check_bands():
    # A change in either output must occur at one of these rounding boundaries.
    points = {F(0), F(5)}
    points.update(i+HALF for i in range(5))
    points.update((i+HALF)/SHARE for i in range(3))
    probes = sorted(points)
    probes += [(l+h)/2 for l, h in zip(probes, probes[1:])]
    for k in (-2, 0, 1, 17):
        for t in probes:
            g = 5*k+t
            assert nearest(SHARE*nearest(g)) - nearest(SHARE*g) == band(g)
    assert ((F(5, 6)-HALF)+(F(9, 2)-F(25, 6)))/5 == F(2, 15)


def span(old, new, published):
    """Pointwise outer bounds, treating printed levels as rounded values."""
    def radius(text):
        return F(1, 2*10**len(text.split(".")[1]))
    a, b = F(old), F(new)
    lo = 1000*((b-radius(new))/(a+radius(old))-1)
    hi = 1000*((b+radius(new))/(a-radius(old))-1)
    assert lo < published+HALF and hi >= published-HALF
    # Intersect with [published - 1/2, published + 1/2). A closed top uses
    # ordinary nearest. For an excluded top take the left limit instead.
    left = max(lo, published-HALF)
    right = min(hi, published+HALF)
    assert left < right
    high = (nearest(SHARE*right) if hi < published+HALF
            else ceil(SHARE*right+HALF)-1)
    return lo, hi, nearest(SHARE*left), high


def inputs(series, form):
    raw = records("ordinary.csv")
    assert [int(r["october"]) for r in raw] == list(range(2000, 2025))
    assert not raw[0]["published_pct"] and not raw[0]["following_march_pct"]
    rows = {int(r["october"]): r for r in raw}
    for y, row in rows.items():
        assert len(row["level"].split(".")[1]) == (1 if y <= 2006 else 3)
        assert row["source"] == ("archive" if y <= 2018 else "summary")
        if y >= 2018:
            assert F(row["level"])*1000 == series["U", "S49B", "SA0", y]["M10"]
    summaries = records("summaries.csv")
    assert [int(s["october"]) for s in summaries] == [2013, 2015, 2016, *range(2018, 2025)]
    for check in summaries:
        y = int(check["october"])
        assert check["prior"] == rows[y-1]["level"]
        assert check["current"] == rows[y]["level"]
        assert check["published_pct"] == rows[y]["published_pct"]
        assert check["url"].endswith(f"{y}10.pdf")
    sources = records("historical_sources.csv")
    lookup = {item["id"]:item for item in sources}
    assert len(lookup) == len(sources) == 15
    assert lookup["form"]["url"] == form["url"]
    assert lookup["board"]["date_or_coverage"] == "2015-12-10"
    for y in (2013, 2015, 2016):
        source = lookup[f"release{y}"]
        assert source["date_or_coverage"].startswith(f"{y}-11-")
        assert rows[y]["published_pct"]+"%" in source["locator"]
    for y in (2015, *range(2018, 2025)):
        source = lookup[f"local{y}"]
        assert source["date_or_coverage"].startswith(f"{y}-11-")
        assert rows[y]["level"] in source["locator"]
        assert rows[y]["published_pct"]+"%" in source["locator"]
    return rows


def compute(series, form):
    check_bands()
    rows = inputs(series, form)
    detailed, selected = StringIO(), []
    writer = csv.writer(detailed, lineterminator="\n")
    writer.writerow(["march", "prior_oct", "current_oct", "growth_pct", "published_pct",
                     "growth_first_pct", "scale_first_pct", "board_pct", "ceiling_pct",
                     "floor_early_pct", "floor_direct_pct", "growth_low_pct", "growth_high_pct",
                     "early_sensitive", "direct_sensitive", "direct_given_published_pct",
                     "cutoff_lower_open", "cutoff_upper_closed"])
    misses = {k: [] for k in ("growth_first", "scale_first", "ceiling", "floor_early", "floor_direct")}
    lower, upper, sensitive = [], [], []
    robust = {}
    for y in range(2001, 2025):
        year = y+1
        old, new = rows[y-1]["level"], rows[y]["level"]
        ratio = F(new)/F(old)
        g = 1000*(ratio-1)
        p = 10*F(rows[y]["published_pct"])
        posted = 10*F(rows[y]["following_march_pct"])
        assert p == nearest(g) and posted.denominator == 1
        value = SHARE*g
        early, direct = nearest(SHARE*p), nearest(value)
        rival = [early, direct, ceil(value), floor(SHARE*p), floor(value)]
        assert 0 <= min(rival) <= max(rival) < CAP
        assert early-direct == band(g)
        assert [rival[i] for i in (0,1,3,4)] == [
            precision.rate(ratio**2, first, hard)
            for hard in (False, True) for first in (True, False)]
        for key, result in zip(misses, rival):
            if min(CAP, result) != posted:
                misses[key].append(year)

        lo, hi, direct_low, direct_high = span(old, new, p)
        assert 0 <= lo <= g <= hi and ceil(SHARE*hi) < CAP
        robust[year] = (SHARE*lo-posted, SHARE*hi-posted+1)
        varies_early = nearest(SHARE*nearest(lo)) != nearest(SHARE*nearest(hi))
        varies_direct = nearest(SHARE*lo) != nearest(SHARE*hi)
        if varies_early or varies_direct:
            sensitive.append((year, varies_early, varies_direct))
        assert direct_low == direct_high == direct
        if early != direct:
            assert not varies_early and not varies_direct and early == posted == direct+1
            selected.append(f"{year} & {pct(g, 6)}\\% & {pct(p)}\\% & {pct(early)}\\% "
                            f"& {pct(direct)}\\% & {pct(posted)}\\% \\\\")

        # Code c = floor(value + 1 - t) iff value - c < t <= value - c + 1.
        lower.append((value-posted,year))
        upper.append((value-posted+1,year))
        writer.writerow([year, old, new, pct(g,6), pct(p), pct(early), pct(direct),
                         pct(posted), *map(pct,rival[2:]), pct(lo,6), pct(hi,6),
                         int(varies_early), int(varies_direct), pct(direct_low),
                         value-posted, value-posted+1])
    assert misses["growth_first"] == []
    assert misses["scale_first"] == [2014,2016,2017]
    assert [y for y in misses["ceiling"] if y >= 2020] == [2020,2023,2025]
    assert len(selected) == 3
    assert max(lower)[0] > min(upper)[0]
    assert (max(lower)[1], min(upper)[1]) == (2011,2014)
    assert robust[2011][0] > robust[2014][1]
    assert [y for y,e,d in sensitive if e] == [2002,2004,2005,2006,2007]
    assert [y for y,e,d in sensitive if d] == [2005,2006]
    assert list(map(len, misses.values())) == [0,3,13,10,11]
    print("Ordinary increases 2002-2025, 24 cases. Mismatches", misses)
    print("Level bounds only, varying codes (year, growth first, scale first)", sensitive)
    print("Conditioning also on printed growth fixes all 24 direct codes.")
    print("Common cutoff needs t greater than", *max(lower), "and at most", *min(upper))
    return {"history.csv": detailed.getvalue(),
            "history_rows.tex": "\n".join(selected)+"\n"}


def verify(series, form, folder):
    for name, data in compute(series, form).items():
        assert data.encode("utf-8") == (ROOT/name).read_bytes(), name
        if folder:
            (folder/name).write_bytes(data.encode("utf-8"))
