"""Constrained resets with cent codes. No assumptions about realized use."""
from fractions import Fraction as F
from itertools import combinations_with_replacement, product
from math import ceil, floor


def bounds(p, lo, hi):
    """Hard limits apply to the amount paid. Empty if they admit no cent."""
    pair = ceil(p*lo), floor(p*hi)
    if pair[0] > pair[1]:
        raise ValueError('No payable amount')
    return pair


def clip(x, interval):
    lo, hi = interval
    return max(lo, min(hi, x))


def plan(ranges, target, tolerance=None):
    """Achieve least spread at a given maximum extra individual miss."""
    assert ranges and all(a <= b for a,b in ranges)
    assert tolerance is None or (isinstance(tolerance, int) and tolerance >= 0)
    choices = list(ranges)
    if tolerance is not None:
        choices = []
        for a, b in ranges:
            best = clip(target, (a, b))
            choices.append((max(a, best-tolerance), min(b, best+tolerance)))
    high_min = max(a for a, b in choices)
    low_max = min(b for a, b in choices)
    if high_min <= low_max:
        common = clip(target, (high_min, low_max))
        return 0, [common] * len(choices)
    return high_min-low_max, [clip(high_min, pair) for pair in choices]


def minimum_tolerance(ranges, target):
    """Additional miss needed for any common payment, or None if infeasible."""
    low = max(a for a, b in ranges)
    high = min(b for a, b in ranges)
    if low > high:
        return None
    common = clip(target, (low, high))
    return max(abs(common-clip(target, pair)) for pair in ranges)


def exhaust():
    intervals = list(combinations_with_replacement(range(1, 6), 2))
    tests = 0
    for count in (2, 3):
        for ranges in combinations_with_replacement(intervals, count):
            tuples = list(product(*(range(a,b+1) for a,b in ranges)))
            for target in range(7):
                distances = [min(abs(x-target) for x in range(a,b+1)) for a,b in ranges]
                def excess(t):
                    return max(abs(x-target)-d for x,d in zip(t, distances))
                losses = [(max(t)-min(t), excess(t)) for t in tuples]
                assert minimum_tolerance(ranges, target) == min(
                    (d for spread,d in losses if spread == 0), default=None)
                for tol in (None, 0, 1, 2, 3, 4):
                    expected = min(spread for spread,d in losses if tol is None or d <= tol)
                    result, choice = plan(ranges, target, tol)
                    assert result == expected == max(choice)-min(choice)
                    assert tuple(choice) in tuples and (tol is None or excess(choice) <= tol)
                    tests += 1
    print('Exhaustive reset comparisons', tests)
    assert tests == 33600


def verify(data):
    def national(y, m):
        return data['U', '0000', 'SA0', y][m]
    base = national(2024, 'M10')
    def goal(index):
        return floor(F(100000*index, base) + F(1, 2))
    def annual(p):
        return bounds(p, F(1), F(103,100))
    first = [clip(goal(m), annual(100000)) for m in [national(2025, 'M09'), 325604]]
    target = goal(national(2026, 'M10'))
    ranges = [annual(p) for p in first]
    assert (target, ranges) == (106921, [(102894,105980), (103000,106090)])
    shared = max(a for a,b in ranges), min(b for a,b in ranges)
    assert shared == (103000,105980) and minimum_tolerance(ranges, target) == 110
    assert plan(ranges, target) == (0, [105980,105980])
    print('Original-base target, ranges, common codes and closest common (cents)',
          target, ranges, shared, shared[1]-shared[0]+1, clip(target, shared))
    for d in range(111):
        gap, chosen = plan(ranges, target, d)
        assert (gap, chosen) == (110-d, [105980,106090-d])
        if d in (0, 55, 110):
            print('Tolerance, spread, choices and misses in cents', d, gap, chosen,
                  [target-x for x in chosen])
    assert minimum_tolerance(ranges, goal(330000)) == 0
    assert plan(ranges, goal(330000), 0) == (0, [104542,104542])
    # A pre-round rate cap may yield a posted amount above a hard payment cap.
    assert annual(10019) == (10019, 10319)
    assert floor(10019*F(103, 100) + F(1, 2)) == 10320
    try:
        bounds(10019, F(103, 100), F(103, 100))
    except ValueError:
        pass
    else:
        raise AssertionError('Interval containing no cent')
    menu = [{floor(F(p*i,100)+F(1,2)) for i in (100,102)} for p in (100,101)]
    assert menu == [{100,102},{101,103}] and not menu[0] & menu[1]
    exhaust()
    return ranges, target
