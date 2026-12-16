"""Scoped hybrid-property type conversion for graphene-sqlalchemy 2.x."""

import ast
from contextlib import contextmanager
from types import UnionType
from typing import Union
from typing import get_args
from typing import get_origin

import graphene
import graphene_sqlalchemy.types

_SCALAR_TYPES = {
    bool: graphene.Boolean,
    float: graphene.Float,
    int: graphene.Int,
    str: graphene.String,
}
_SCALAR_NAMES = {
    python_type.__name__: graphql_type for python_type, graphql_type in _SCALAR_TYPES.items()
}


def _scalar_from_syntax(node):
    if isinstance(node, ast.Name):
        return _SCALAR_NAMES.get(node.id)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        pairs = ((node.left, node.right), (node.right, node.left))
        for nullable, scalar in pairs:
            if isinstance(nullable, ast.Constant) and nullable.value is None:
                return _scalar_from_syntax(scalar)
    if isinstance(node, ast.Subscript):
        wrapper = node.value
        if isinstance(wrapper, ast.Name) and wrapper.id == 'Optional':
            return _scalar_from_syntax(node.slice)
        if (
            isinstance(wrapper, ast.Attribute)
            and isinstance(wrapper.value, ast.Name)
            and wrapper.value.id == 'typing'
            and wrapper.attr == 'Optional'
        ):
            return _scalar_from_syntax(node.slice)
    return None


def _infer_scalar(hybrid_prop):
    getter = getattr(hybrid_prop, 'fget', None)
    try:
        annotation = getattr(getter, '__annotations__', {}).get('return')
    except NameError:
        # A deferred annotation may reference a name unavailable at runtime.
        return None
    if isinstance(annotation, str):
        try:
            syntax = ast.parse(annotation.strip(), mode='eval').body
            # A quoted annotation under __future__.annotations contains a
            # string literal.
            if isinstance(syntax, ast.Constant) and isinstance(
                    syntax.value, str,
            ):
                syntax = ast.parse(syntax.value.strip(), mode='eval').body
            return _scalar_from_syntax(syntax)
        except (SyntaxError, ValueError, RecursionError):
            return None
    if get_origin(annotation) in (Union, UnionType):
        items = get_args(annotation)
        if len(items) == 2 and type(None) in items:
            annotation = next(item for item in items if item is not type(None))
    for python_type, graphql_type in _SCALAR_TYPES.items():
        if annotation is python_type:
            return graphql_type
    return None


def convert_sqlalchemy_hybrid_method(hybrid_prop, resolver, **field_kwargs):
    """Build a hybrid field with the original Int fallback."""
    field_kwargs.setdefault('type', graphene.Int)
    return graphene.Field(resolver=resolver, **field_kwargs)


@contextmanager
def patch_hybrid_properties(*, default_type=graphene.Int):
    """Infer hybrid field types while defining SQLAlchemyObjectType subclasses.

    Applies to graphene-sqlalchemy 2.x and temporarily replaces a module-level
    hook. Define types in a single thread, typically at application startup.
    """
    target = graphene_sqlalchemy.types
    previous = target.convert_sqlalchemy_hybrid_method

    def convert(hybrid_prop, resolver, **field_kwargs):
        if 'type' not in field_kwargs:
            field_kwargs['type'] = _infer_scalar(hybrid_prop) or default_type
        return convert_sqlalchemy_hybrid_method(
            hybrid_prop, resolver, **field_kwargs,
        )

    target.convert_sqlalchemy_hybrid_method = convert
    try:
        yield
    finally:
        target.convert_sqlalchemy_hybrid_method = previous
