# Stage 1 audit

All 50 cases passed in each of ten fresh pytest processes. Median wall time
including the launcher was 2.841 seconds. Each run reported four warnings.
See baseline.json for the base revision and individual timings.

## T1. A numeric response passes the Boolean schema assertion

In test_patch.py lines 164-170, dictionary equality accepts 1.0 for True.
The following isolated mutation passes under the locked environment.

```python
import test_patch as t, python_graphene_patch as p, graphene
p._SCALAR_NAMES['bool'] = graphene.Float
t.test_sqlalchemy_object_types_use_inferred_and_explicit_fields()
```

Stage 2 can verify that checking Feature._meta.fields['enabled'].type
against graphene.Boolean and using an identity check for True catches
the mutation. The converter unit tests separately check scalar identity.
The schema test also checks the label override and score fallback.

## Coverage and exclusions

- main.py and python_graphene_patch/__init__.py retain a documented public
  converter and compatibility import. The scoped converter adds inference
  and restores the previous hook. Comments explain threading, deferred
  evaluation and forward references. No redundant wrapper, dead path,
  restating comment or confirmed runtime defect identified.
- test_main.py and test_patch.py contain meaningful failure conditions.
  Similar department queries exercise Relay IDs, direct hybrid resolution
  and HTTP serialization. The subprocess checks import isolation and
  database preservation. No duplicate logic requiring removal or fixed
  sleeps found. No deletion proposed.
