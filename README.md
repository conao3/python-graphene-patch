<p align="center"><img src="docs/assets/banner.png" alt="graphene-patch: Gives graphene-sqlalchemy a default type for SQLAlchemy hybrid properties" width="880"></p>

<p align="center"><strong>Gives graphene-sqlalchemy a default type for SQLAlchemy hybrid properties</strong></p>

<p align="center"><a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/python-graphene-patch" alt="License"></a> <a href="https://github.com/conao3/python-graphene-patch/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-graphene-patch?style=flat" alt="GitHub stars"></a></p>

<p align="center"><a href="#overview">Overview</a> | <a href="#getting-started">Getting Started</a> | <a href="#running-the-demo">Running the Demo</a> | <a href="#running-tests">Running Tests</a> | <a href="#license">License</a></p>

<h1>graphene-patch</h1>

## Overview

graphene-sqlalchemy 2.3 defaults SQLAlchemy hybrid properties to GraphQL
`String`, even when their Python getters declare another return type.
This package lets you infer scalar types while defining your Graphene types
without leaving a patch installed for the rest of the process.

## Getting Started

With Python 3.11+ and Poetry, run `poetry install` from the repository.
Use the context manager around the definitions of your
`SQLAlchemyObjectType` subclasses:

```python
import graphene
from graphene_sqlalchemy import SQLAlchemyObjectType
from graphene_sqlalchemy.types import ORMField

from python_graphene_patch import patch_hybrid_properties

# ProductModel is your SQLAlchemy model. Its hybrid properties price and
# in_stock return float and bool, respectively.
with patch_hybrid_properties(default_type=graphene.String):
    class Product(SQLAlchemyObjectType):
        code = ORMField(type=graphene.ID)

        class Meta:
            model = ProductModel
```

The converter chooses a type in this order:

1. An explicit `ORMField(type=...)` on the Graphene type, such as `code` above.
2. A supported getter return annotation: `bool` → `Boolean`, `int` → `Int`,
   `float` → `Float`, or `str` → `String`. `Optional[T]`, `Union[T, None]`,
   and `T | None` use the same scalar. Recognized string annotations, including
   quoted arguments such as `Optional['str']`, work without evaluating
   annotation expressions.
3. The configured `default_type`. If omitted, it is `graphene.Int`, the
   default used by the original workaround. Set it to `graphene.String` to
   retain graphene-sqlalchemy's fallback for unannotated or unsupported types.

Inference selects the scalar only; use `ORMField(required=True)` to make a
GraphQL field non-null. For types not listed above, use an explicit override.
The original converter function remains available as
`main.convert_sqlalchemy_hybrid_method` and does not infer types.

The patch is restored even if type construction raises. It temporarily changes
a process-wide hook, so use it during single-threaded schema setup, not while
handling requests or building schemas concurrently.

## Running the Demo

```bash
poetry run python main.py
```

Open [GraphiQL](http://localhost:5000/graphql) and run:

```graphql
{
  allDepartments {
    edges {
      node {
        name
        nameLen
      }
    }
  }
}
```

The demo seeds two departments in a fresh in-memory SQLite database for each
process. It does not create, reuse, or overwrite `db.sqlite3`.

## Running Tests

```bash
poetry run pytest -vv
```

The tests use synthetic fixtures and Flask's test client. They don't require a
listener or network access.

## License

Apache License 2.0
