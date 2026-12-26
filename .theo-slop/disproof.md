# Stage 2 independent review

Reviewed commit `8b4224c55fb30a764d3b132123dc3f20461cc53d`.
The sole finding in audit.json survived. None were disproved or vetoed.
On CPython 3.11.18 with locked packages and pytest 9.2.0, the baseline
passed all 50 tests with four warnings.

## T1 survived - Boolean schema coverage

The README promises Boolean for bool. In test_patch.py the future import
turns the enabled getter's annotation into the string `'bool'`. The
scoped converter uses Float when inference returns None. The existing
dictionary comparison accepts a numeric result because `1.0 == True`.

The strongest objection is that test_supported_scalar_annotations checks
scalar identity. It covers the bool class and strings containing bool in
optional expressions. A global change to the bool name mapping would
therefore fail other cases. To isolate the missing case, I reran pytest
in the same interpreter after installing this in-memory replacement.

```python
import pytest
import python_graphene_patch as p

original = p._infer_scalar

def mutant(prop):
    if getattr(prop.fget, '__annotations__', {}).get('return') == 'bool':
        return None
    return original(prop)

p._infer_scalar = mutant
pytest.main(['-q', '-p', 'no:cacheprovider'])
```

All 50 cases passed again. Capturing the schema test's locals on return
gave these results. The label stayed '7' and the score stayed 1.5.

| Case | enabled field | enabled result | Existing test |
| --- | --- | --- | --- |
| Baseline | Boolean | True | pass |
| Stage 1 bool name mapped to Float | Float | 1.0 | pass |
| Bare postponed bool falls back | Float | 1.0 | pass |

Keep the error and full response checks at test_patch.py lines 164-170.
Check `Feature._meta.fields['enabled'].type is graphene.Boolean` and
`result.data['feature']['enabled'] is True` as well. Each distinguishes
both mutations from baseline. This finding concerns test coverage only.

## Supplemental leads outside the finding count

- **10wh.md - reject the proposed cache.** I repeated the cold-cache
  field conversion benchmark with 5,000 properties and 12 pairs per
  workload, alternating which variant ran first. The geometric mean
  speedup was 2.190x for the repeated quoted optional float and 1.007x
  with a distinct trailing comment per annotation. The demo constructs
  one hybrid field with a runtime union. It gets no string cache hits.
  More importantly, a str subclass with `__hash__ = None` containing
  'bool' produced Boolean through the scoped hook and raised TypeError
  with the proposed LRU wrapper. The repeated-input win cannot justify
  breaking that caller.
- **ci-wins.md - reject the workflow change.** The single job installs
  Poetry and locked dependencies before running pytest. Immediate local
  reuse excludes restoring and saving a hosted cache. The one pair
  establishes no end-to-end 1.5x win. No actions lock change is needed.

## Compatibility and timing

The public converter retains its Int default and main re-exports the
same object, verified by identity. The scoped hook honors explicit types
and restores the previous converter. The demo schema, Relay queries,
Flask endpoint and import isolation tests exercise separate contracts.
No changes to the recorded API, source, tests or workflow are proposed
beyond the future T1 test assertions. No test sleeps were found. The
import subprocess has no timed victim sleep to shorten.
