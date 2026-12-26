from __future__ import annotations

from typing import Optional
from typing import Union

import graphene
import graphene_sqlalchemy
import graphene_sqlalchemy.types
import pytest
import sqlalchemy.orm
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.schema import Column
from sqlalchemy.types import Integer

from python_graphene_patch import convert_sqlalchemy_hybrid_method
from python_graphene_patch import patch_hybrid_properties


def make_hybrid(annotation, *, annotated=True):
    def read_value(obj):
        return obj.value

    if annotated:
        read_value.__annotations__['return'] = annotation
    return hybrid_property(read_value)


@pytest.mark.parametrize(
    ('annotation', 'expected'),
    [
        (bool, graphene.Boolean),
        (float, graphene.Float),
        (int, graphene.Int),
        (str, graphene.String),
        (Optional[bool], graphene.Boolean),
        (float | None, graphene.Float),
        (None | str, graphene.String),
        ('str', graphene.String),
        ('Optional[float]', graphene.Float),
        ('typing.Optional[bool]', graphene.Boolean),
        ('None | str', graphene.String),
        ('bool | None', graphene.Boolean),
        ('"typing.Optional[float]"', graphene.Float),
        (Optional['str'], graphene.String),
        (Optional['bool | None'], graphene.Boolean),
        ('Optional["str"]', graphene.String),
        ('typing.Optional["float"]', graphene.Float),
        ('"str" | None', graphene.String),
        (Union[str, None], graphene.String),
        ('Union[str, None]', graphene.String),
        ('typing.Union[None, "float"]', graphene.Float),
    ],
)
def test_supported_scalar_annotations(annotation, expected):
    with patch_hybrid_properties(default_type=graphene.ID):
        field = graphene_sqlalchemy.types.convert_sqlalchemy_hybrid_method(
            make_hybrid(annotation),
            None,
        )
    assert field.type is expected


@pytest.mark.parametrize(
    'annotation',
    [
        dict, [], int | float, 'list[int]', 'str()', 'Unresolved',
        'Optional[', '', Optional['Unresolved'], Optional['list[int]'],
        'Optional["Optional["]', 'Union[int, float]', 'Union[int, float, None]',
        'Union[int]', 'Union[None, None]', 'other.Union[int, None]',
    ],
)
def test_unsupported_annotations_use_fallback(annotation):
    with patch_hybrid_properties(default_type=graphene.String):
        field = graphene_sqlalchemy.types.convert_sqlalchemy_hybrid_method(
            make_hybrid(annotation),
            None,
        )
    assert field.type is graphene.String


def test_unannotated_retains_int_default():
    with patch_hybrid_properties():
        field = graphene_sqlalchemy.types.convert_sqlalchemy_hybrid_method(
            make_hybrid(None, annotated=False),
            None,
        )
    assert field.type is graphene.Int


def test_original_converter_still_defaults_to_int():
    assert convert_sqlalchemy_hybrid_method(
        make_hybrid(str), None,
    ).type is graphene.Int


def test_explicit_type_and_field_options_win():
    resolver = object()
    with patch_hybrid_properties():
        field = graphene_sqlalchemy.types.convert_sqlalchemy_hybrid_method(
            make_hybrid(int),
            resolver,
            type=graphene.ID,
            required=True,
            description='Explicit',
        )
    assert isinstance(field.type, graphene.NonNull)
    assert field.type.of_type is graphene.ID
    assert field.description == 'Explicit'
    assert field.resolver is resolver


def test_context_restores_previous_converter_after_nested_exception(
        monkeypatch,
):
    previous = object()
    monkeypatch.setattr(
        graphene_sqlalchemy.types,
        'convert_sqlalchemy_hybrid_method',
        previous,
    )
    with patch_hybrid_properties():
        outer = graphene_sqlalchemy.types.convert_sqlalchemy_hybrid_method
        with pytest.raises(ValueError, match='schema failure'), patch_hybrid_properties():
            assert graphene_sqlalchemy.types.convert_sqlalchemy_hybrid_method is not outer
            raise ValueError('schema failure')
        assert graphene_sqlalchemy.types.convert_sqlalchemy_hybrid_method is outer
    assert graphene_sqlalchemy.types.convert_sqlalchemy_hybrid_method is previous


def test_sqlalchemy_object_types_use_inferred_and_explicit_fields():
    base = sqlalchemy.orm.declarative_base()

    class FeatureModel(base):
        __tablename__ = 'feature'
        id = Column(Integer, primary_key=True)

        @hybrid_property
        def enabled(self) -> bool:
            return True

        @hybrid_property
        def label(self) -> int:
            return 7

        @hybrid_property
        def score(self):
            return 1.5

    with patch_hybrid_properties(default_type=graphene.Float):
        class Feature(graphene_sqlalchemy.SQLAlchemyObjectType):
            label = graphene_sqlalchemy.types.ORMField(type=graphene.String)

            class Meta:
                model = FeatureModel

    assert Feature._meta.fields['enabled'].type is graphene.Boolean

    class Root(graphene.ObjectType):
        feature = graphene.Field(Feature)

    result = graphene.Schema(query=Root).execute(
        '{ feature { enabled label score } }',
        root_value=Root(feature=FeatureModel()),
    )
    assert not result.errors
    assert result.data == {
        'feature': {
            'enabled': True,
            'label': '7',
            'score': 1.5,
        },
    }
    assert result.data['feature']['enabled'] is True


def test_quoted_optional_annotation_resolves_in_a_schema():
    base = sqlalchemy.orm.declarative_base()

    class QuotedModel(base):
        __tablename__ = 'quoted'
        id = Column(Integer, primary_key=True)
        label = make_hybrid(Optional['str'])
        value = 'hello'

    with patch_hybrid_properties():
        class Quoted(graphene_sqlalchemy.SQLAlchemyObjectType):
            class Meta:
                model = QuotedModel

    class Root(graphene.ObjectType):
        quoted = graphene.Field(Quoted)

    result = graphene.Schema(query=Root).execute(
        '{ quoted { label } }',
        root_value=Root(quoted=QuotedModel()),
    )
    assert not result.errors
    assert result.data == {'quoted': {'label': 'hello'}}
