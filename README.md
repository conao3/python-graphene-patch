<p align="center"><img src="docs/assets/banner.png" alt="graphene-patch: Gives graphene-sqlalchemy a default type for SQLAlchemy hybrid properties" width="880"></p>
<p align="center"><strong>Gives graphene-sqlalchemy a default type for SQLAlchemy hybrid properties</strong></p>
<p align="center"><a href="LICENSE"><img src="https://img.shields.io/github/license/conao3/python-graphene-patch" alt="License"></a> <a href="https://github.com/conao3/python-graphene-patch/stargazers"><img src="https://img.shields.io/github/stars/conao3/python-graphene-patch?style=flat" alt="GitHub stars"></a></p>
<p align="center"><a href="#installation">Installation</a> | <a href="#usage">Usage</a> | <a href="#type-mapping">Type Mapping</a> | <a href="#license">License</a></p>

In `graphene-sqlalchemy` 2.3, SQLAlchemy `@hybrid_property` attributes fall back to generic string fields unless every property is manually redeclared on the GraphQL object type. `graphene-patch` inspects Python return type annotations on hybrid properties inside a scoped context manager and maps them to GraphQL scalar types automatically. Unannotated properties fall back to a configurable default type.

## Installation

Clone the repository and install dependencies with Poetry:

```bash
git clone https://github.com/conao3/python-graphene-patch.git
cd python-graphene-patch
poetry install
```

## Usage

Wrap your `SQLAlchemyObjectType` class definitions in `patch_hybrid_properties`:

```python
from typing import Optional
import graphene
from graphene_sqlalchemy import SQLAlchemyObjectType
from sqlalchemy import Column, Integer, String
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import declarative_base

from graphene_patch import patch_hybrid_properties

Base = declarative_base()

class UserModel(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    first_name = Column(String)
    last_name = Column(String)

    @hybrid_property
    def full_name(self) -> Optional[str]:
        return f"{self.first_name} {self.last_name}"

with patch_hybrid_properties(default_type=graphene.Int):
    class User(SQLAlchemyObjectType):
        class Meta:
            model = UserModel
```

`User` now exposes `fullName` as a `graphene.String` field rather than requiring manual field overrides.

## Type Mapping

- `bool` maps to `graphene.Boolean`
- `int` maps to `graphene.Int`
- `float` maps to `graphene.Float`
- `str` maps to `graphene.String`
- `Optional[T]` and `Union[T, None]` unwrap cleanly to the matching scalar type
- Unannotated hybrid properties use the `default_type` passed to `patch_hybrid_properties`

## License

Licensed under the [Apache License 2.0](LICENSE). Copyright (c) conao3.
