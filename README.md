# When an inflation index disappears

What happens when the month named in a rent adjustment clause has no published index? San Francisco chose a geometric mean to replace October 2025. A commissioner proposed using December once. Under one calculation the two proposals give the same first rent, then different rents a year later.

**[Read the working paper](replication/paper/paper.pdf)** · [Editable source](replication/paper/paper.tex) · [Replication guide](replication/README.md) · [Terms and attribution](NOTICE.md)

## Where the rounding order matters

Both calculations round the final rent increase to the nearest tenth of a percentage point. One rounds CPI growth before multiplying by 60%. The other uses the change calculated from the printed index levels. Only three of the [24 ordinary increases](replication/history.csv) distinguish them.

| Effective March | Round growth first | Multiply first | Rent Board rate |
| --- | ---: | ---: | ---: |
| 2014 | 1.0% | 0.9% | 1.0% |
| 2016 | 1.6% | 1.5% | 1.6% |
| 2017 | 2.2% | 2.1% | 2.2% |

Rounding growth first matches 24 of 24 rates for March 2002–2025. Multiplying first matches 21. The historical check spans a geographic revision. It cannot tell us what precision the Board used for the missing month.

With growth rounded first, two full increases on $1,000 and cent rounding at each adjustment, the adopted mean gives a second rent of $1,039.37 and the one-time December proposal gives $1,038.35. Multiplying first erases that $1.02 difference. In the note to Table 1, the 1.8% first rate refers to the staff proposal using two December comparisons.

The payment paths are hypothetical. The paper also asks when annual limits let two paths reach a common payment even if an index target is out of reach. The case register is exploratory. The examples do not determine any individual obligation.

## Reproduce the paper

From the repository root, run the following with CPython 3.9 or later and assertions enabled. The numerical replay uses the standard library and runs offline in a temporary directory.

```sh
python3 -IBS reproduce.py --check
python3 -IBS reproduce.py --quick
python3 -IBS reproduce.py
```

The first command verifies the file manifest. The second also checks the historical rates and the two rent paths independently. The third runs the complete analysis, including the agreement intervals, reset examples and historical comparison, and compares the generated TeX with the paper. To retain the five tables and three TeX fragments, run `python3 -IBS replication/replay.py output` with a fresh destination.

To rebuild the included PDF, run `python3 -IBS reproduce.py --paper` with Tectonic 0.17.0 on PATH and its matching fonts and bundle already cached. The ordinary analysis requires no TeX installation.

The [data guide](replication/README.md) separates offline checks from optional acquisition of public sources. The archive screen begins with 611 recorded hits. Rechecking its original denominators and document readings requires upstream files. The 2015 Rent Board announcement was available as indexed agency text. See the [source register](replication/historical_sources.csv).

## Edition and citation

Third working-paper edition, 28 December 2026. This is the first software release, v1.0.0. Cite the paper by title and edition and the software using [CITATION.cff](CITATION.cff). Feldsparc maintains the distribution. The manuscript describes the autonomous use of OpenAI Codex, automated critique by Anthropic Claude and feedback that prompted the revisions. No journal acceptance or personal authorship is claimed.
