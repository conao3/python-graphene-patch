import runpy
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import flask
import graphene
import graphene.test

import main


def test_main():
    client = graphene.test.Client(main.schema)
    result = client.execute('''
{
    allDepartments {
        edges {
            node {
                id
                name
            }
        }
    }
}
''')

    assert result == {
        'data': {
            'allDepartments': {
                'edges': [
                    {
                        'node': {
                            'id': 'RGVwYXJ0bWVudDox',
                            'name': 'Engineering',
                        },
                    },
                    {
                        'node': {
                            'id': 'RGVwYXJ0bWVudDoy',
                            'name': 'Human Resources',
                        },
                    },
                ],
            },
        },
    }


def test_hybrid_property():
    client = graphene.test.Client(main.schema)
    result = client.execute('''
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
''')

    assert result == {
        'data': {
            'allDepartments': {
                'edges': [
                    {
                        'node': {
                            'name': 'Engineering',
                            'nameLen': 11,
                        },
                    },
                    {
                        'node': {
                            'name': 'Human Resources',
                            'nameLen': 15,
                        },
                    },
                ],
            },
        },
    }


def test_graphql_endpoint():
    client = main.app.test_client()
    response = client.post(
        '/graphql',
        json={'query': '{ allDepartments { edges { node { name nameLen } } } }'},
    )
    assert response.status_code == 200
    assert response.get_json() == {
        'data': {
            'allDepartments': {
                'edges': [
                    {'node': {'name': 'Engineering', 'nameLen': 11}},
                    {'node': {'name': 'Human Resources', 'nameLen': 15}},
                ],
            },
        },
    }


def test_graphiql_endpoint():
    response = main.app.test_client().get(
        '/graphql', headers={'Accept': 'text/html'},
    )
    assert response.status_code == 200
    assert response.mimetype == 'text/html'
    assert b'GraphiQL' in response.data


def test_null_department_name_is_a_null_graphql_value():
    class Root(graphene.ObjectType):
        department = graphene.Field(main.Department)

    result = graphene.Schema(query=Root).execute(
        '{ department { nameLen } }',
        root_value=Root(department=main.DepartmentModel(name=None)),
    )
    assert not result.errors
    assert result.data == {'department': {'nameLen': None}}


def test_demo_import_does_not_replace_converter_or_touch_existing_database(
        tmp_path,
):
    database = tmp_path / 'db.sqlite3'
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute(
            'CREATE TABLE department (id INTEGER PRIMARY KEY, name TEXT)',
        )
        connection.execute(
            'INSERT INTO department VALUES (99, ?)', ('Existing',),
        )

    original_bytes = database.read_bytes()
    subprocess.run(
        [
            sys.executable,
            '-B',
            '-c',
            '''
import sys
sys.path.insert(0, sys.argv[1])
from graphene_sqlalchemy import types
original = types.convert_sqlalchemy_hybrid_method
import main
assert types.convert_sqlalchemy_hybrid_method is original
''',
            str(Path(main.__file__).parent),
        ],
        cwd=tmp_path,
        check=True,
    )

    assert database.read_bytes() == original_bytes


def test_script_starts_flask_app_with_graphql_route(monkeypatch):
    seen = []

    def inspect_app(app):
        seen.append(
            app.test_client().post(
                '/graphql',
                json={
                    'query': '{ __typename }',
                },
            ),
        )

    monkeypatch.setattr(flask.Flask, 'run', inspect_app)
    runpy.run_path(main.__file__, run_name='__main__')
    assert len(seen) == 1
    assert seen[0].status_code == 200
    assert seen[0].get_json() == {'data': {'__typename': 'Query'}}
