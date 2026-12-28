"""San Francisco. Exact squared breakpoints, integer cent carries and a residue census.

Rates are tenths of a percentage point. The floor at 0.4 on the gross
factor is inactive throughout the local window. No legal authority is inferred.
"""
from collections import Counter
import csv
from fractions import Fraction as F
from math import isqrt, lcm, log, sqrt

from remedy import inverse_all


def root_code(square, scale, nearest=True):
    """Round scale * sqrt(square) to an integer. Near ties never use floats."""
    k = scale * (2 if nearest else 1)
    i = isqrt(k * k * square.numerator // square.denominator)
    return (i + 1) // 2 if nearest else i


def rate(square_ratio, early=True, hard=False):
    if early:
        growth = root_code(square_ratio, 1000) - 1000
        i = (6 * growth + (0 if hard else 5)) // 10
    else:
        i = root_code(square_ratio, 600, not hard) - 600
    return min(70, i)


def post(cents, i, unit):
    amount = cents * (1000 + i)
    if unit == 'product':
        return F(amount, 1000)
    assert unit in ('nearest', 'down')
    return (amount + (500 if unit == 'nearest' else 0)) // 1000


def forward(n, x2, bridge2, z2, unit, early=True, hard=False):
    i, j = rate(bridge2 / x2, early, hard), rate(z2 / bridge2, early, hard)
    p = post(n, i, unit)
    return i, j, p, post(p, j, unit)


def direct_grid(lo, hi, bridges):
    """Every candidate growth transition, whether or not the posted rate changes."""
    cuts = {lo, hi}
    for b in bridges:
        assert F(98, 100)**2 < lo/b < hi/b < F(110, 100)**2
        for i in range(-20, 100):
            edge = b * F(2001 + 2*i, 2000)**2
            if lo < edge < hi:
                cuts.add(edge)
    return sorted(cuts)


def rate_bins(b2, lo, hi):
    """Earlier independent inverse, evaluated per unit of carry in ratio space."""
    bins = []
    # The input ratio lies in (.98, 1.10) so -15 through 70 cover all codes.
    for i in range(-15, 71):
        u = inverse_all(1000+i, F(1), F(1), F(3, 5), F(2, 5),
                        F(107, 100), F(1, 1000), F(0), F(1, 1000))
        if u is None:
            continue
        left, right = u
        start = max(lo, b2*left**2)
        stop = min(hi, b2*right**2) if right is not None else hi
        if start < stop:
            bins.append((start, stop, i))
    assert bins[0][0] == lo and bins[-1][1] == hi
    assert all(u[1] == v[0] for u, v in zip(bins, bins[1:]))
    return bins


def join(rows):
    runs = []
    for left, right in sorted(rows):
        if runs and runs[-1][1] == left:
            runs[-1] = (runs[-1][0], right)
        else:
            if runs:
                assert runs[-1][1] < left
            runs.append((left, right))
    return runs


def bands(bridges, x2, n, unit, equality):
    """Return squared interval endpoints, fraction of log length and high-end state."""
    lo = bridges[0]
    hi = lo * F(107, 100)**2
    cuts = direct_grid(lo, hi, bridges)
    def match(z2):
        h, k = [forward(n, x2, b, z2, unit)[-1] for b in bridges]
        return (h == k) == equality

    cells = []
    for a, b in zip(cuts, cuts[1:]):
        # Interior check, the lower tie and a left-hand probe at the next edge.
        status = match((a+b)/2)
        assert match(a) == status == match((a+999*b)/1000)
        if status:
            cells.append((a, b))
    runs = join(cells)

    # Reconstruct with the inverse bins and ordinary rational arithmetic.
    first = []
    for b2 in bridges:
        i = next(i for left, right, i in rate_bins(x2, x2, x2*F(11, 10)**2)
                 if left <= b2 < right)
        amount = n * (1+F(i, 1000))
        first.append(amount if unit == 'product' else
                     int(amount + (F(1, 2) if unit == 'nearest' else 0)))
    def inverse_value(k, j):
        value = first[k] * (1 + F(j, 1000))
        if unit == 'product':
            return value
        return int(value + (F(1, 2) if unit == 'nearest' else 0))
    one, two = [rate_bins(b, lo, hi) for b in bridges]
    inverse = []
    for l, r, i in one:
        for u, v, j in two:
            if l >= v or u >= r:
                continue
            if (inverse_value(0, i) == inverse_value(1, j)) == equality:
                inverse.append((max(l, u), min(r, v)))
    assert runs == join(inverse)
    assert match(hi) == bool(runs and runs[-1][1] == hi)
    share = sum(log(b/a) for a, b in runs) / log(hi/lo)
    return runs, share, match(hi)


def census():
    """Composed rounding on the exact-product erasure band. Positive = August higher."""
    a, b = F(1015, 1000), F(1016, 1000)
    size = lcm(a.denominator, b.denominator, (a*b).denominator)
    shift = int(size*a*b)
    assert (size, shift) == (25000, 25781)
    def compose(n, i, j, mode):
        return post(post(n, i, mode), j, mode)

    for unit, expected in [('nearest', (4234, 16531, 4235)), ('down', (4227, 16559, 4214))]:
        offset = F(1, 2) if unit == 'nearest' else F(0)
        histogram = Counter()
        for n in range(1, size+1):
            l, r = compose(n, 15, 16, unit), compose(n, 16, 15, unit)
            assert int(int(a*n + offset)*b + offset) == l
            assert int(int(b*n + offset)*a + offset) == r
            assert compose(n+size, 15, 16, unit) == l + shift
            assert compose(n+size, 16, 15, unit) == r + shift
            histogram[l-r] += 1
        assert dict(histogram) == dict(zip((-1, 0, 1), expected))
        print('August minus mean cents, period', size, 'shift', shift, unit, sorted(histogram.items()))


def write_csv(folder, name, rows):
    if folder:
        with (folder/name).open('w', newline='') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerows(rows)


def audit(data, targets, folder=None):
    def obs(year, month):
        return F(data['U', 'S49B', 'SA0', year]['M%02d' % month], 1000)
    x, prev, a, d, z = obs(2024, 10), obs(2024, 12), obs(2025, 8), obs(2025, 12), obs(2026, 10)
    assert [x, prev, a, d, z] == list(map(F, ('349.370','348.001','357.992','358.568','371.820')))
    assert 'M12' not in data['U', 'S49B', 'SA0', 2026]
    assert 'M10' not in data['U', 'S49B', 'SA0', 2025]
    m2 = a*d
    choices = {'mean': m2, 'Qian': d*d, 'August': a*a}
    rows = [['growth_first', 'strict_share', 'payment', 'method', 'i', 'j', 'first_cents', 'second_cents']]
    pairs = {}
    for early in (True, False):
        for hard in (False, True):
            for unit in ('product', 'nearest', 'down'):
                print('SF rates in tenths, amounts in cents. Growth rounded', early,
                      'strict ceiling', hard, unit)
                for key, b2 in choices.items():
                    result = forward(100000, x*x, b2, z*z, unit, early, hard)
                    rows.append([early, hard, unit, key, *result])
                    print(key, *result)
                    pairs[early, hard, unit, key] = result
                i = rate((d/prev)**2, early, hard)
                assert i == 18
                rows.append([early, hard, unit, 'Staff 2', i, '', post(100000, i, unit), ''])
                print('Staff 2', i, 'M12 2026 absent')
    write_csv(folder, 'options.csv', rows)
    def nearest(key, early=True, hard=False):
        return pairs[early, hard, 'nearest', key]
    assert nearest('mean') == (16, 23, 101600, 103937)
    assert nearest('mean')[:2] == tuple(10*targets['SF '+year] for year in ('2026', '2027'))
    assert nearest('Qian') == (16, 22, 101600, 103835)
    assert nearest('mean', False) == (15, 23, 101500, 103835)
    assert nearest('Qian', False) == nearest('Qian')
    for early in (True, False):
        assert nearest('mean', early, True)[:2] == nearest('Qian', early, True)[:2] == (15, 22)

    intervals = [['rival', 'set', 'start_cents', 'unit', 'left_squared', 'right_squared',
                  'right_included', 'left_approx', 'right_approx']]
    plot = {}
    for start in (100000, 150000, 200000, 300000, 100033):
        for unit in ('product', 'nearest', 'down'):
            path = {k:forward(start, x*x, v, z*z, unit) for k, v in choices.items()}
            assert path['mean'][2] == path['Qian'][2]
            assert path['mean'][3] - path['Qian'][3] >= 100
            print('Observed SF', start, unit, 'mean/Qian/August cents',
                  *[p[3] for p in path.values()])
            if unit == 'nearest' and start in (100000, 150000):
                assert (path['August'][3], path['Qian'][3]) == (
                    (103835, 103835) if start == 100000 else (155752, 155753))
            for key in ('August', 'Qian'):
                eq = key == 'August'
                name = 'equal' if eq else 'different'
                runs, share, endpoint = bands((m2, choices[key]), x*x, start, unit, eq)
                print('SF', key, name, start, unit, len(runs), '%.8f' % share,
                      'includes upper endpoint', endpoint)
                if eq and unit == 'product':
                    assert runs == [(a*a*F(2051, 2000)**2, m2*F(2051, 2000)**2)]
                if eq and unit == 'nearest' and start != 100033:
                    assert len(runs) == {100000:10, 150000:7, 200000:5, 300000:3}[start]
                if not eq:
                    assert len(runs) == 43 and abs(share-.49851107) < 5e-9
                for left, right in runs:
                    closed = endpoint and right == runs[-1][1]
                    intervals.append([key, name, start, unit, left, right, int(closed),
                                      '%.10f' % sqrt(left), '%.10f' % sqrt(right)])
                plot[key, start, unit] = runs
    write_csv(folder, 'precision.csv', intervals)

    def comparison(n, t, unit):
        return tuple(forward(n, x*x, b, F(t)**2, unit)[3] for b in (a*a, m2))
    assert comparison(100000, 365, 'product') == (102718, F('102717.6'))
    assert comparison(100000, 365, 'nearest') == (102718, 102718)
    assert comparison(100033, '367.25', 'nearest') == (103158, 103159)
    assert len(set(comparison(100033, '367.25', 'product'))) == 1
    print('August then mean cents at 365', comparison(100000, 365, 'product'),
          comparison(100000, 365, 'nearest'))
    print('August then mean cents at 367.25', comparison(100033, '367.25', 'product'),
          comparison(100033, '367.25', 'nearest'))
    census()
    return plot, m2, z*z
