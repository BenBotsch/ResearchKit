# bb-research-bench

Intervals and paired comparisons for AI benchmarks.

The package contains the Wilson interval of a proportion and the paired comparison of two methods with a bootstrap over groups. The offline runner, the split check and the resource protocol will follow. The package depends on `bb-research-contracts` and contains no domain labels and no thresholds.

```python
from bb_bench import Score, paired_difference, wilson_interval

print(wilson_interval(44, 49))

# Two questions about the same image are not independent, so they share a group.
old = [Score("q1", "image-1", 0), Score("q2", "image-1", 1), Score("q3", "image-2", 0)]
new = [Score("q1", "image-1", 1), Score("q2", "image-1", 1), Score("q3", "image-2", 1)]
result = paired_difference(old, new, higher_is_better=True)
print(result.difference, result.low, result.high, result.groups)
```

By default every group counts equally. `Weighting.CASES` lets every case count equally, and the result names the choice. A comparison with unpaired cases, differing groups or fewer than two groups raises a `ValueError`.

Versions below 1.0 may change an interface with each minor version.
