import flask
import flask_graphql
import graphene
import graphene_sqlalchemy
import sqlalchemy.engine
import sqlalchemy.ext.hybrid
import sqlalchemy.orm
from sqlalchemy.pool import StaticPool
from sqlalchemy.schema import Column
from sqlalchemy.types import Integer
from sqlalchemy.types import String

from python_graphene_patch import (
    convert_sqlalchemy_hybrid_method as convert_sqlalchemy_hybrid_method,
)
from python_graphene_patch import patch_hybrid_properties

# The demo uses one in-memory database, including across Flask request threads.
engine = sqlalchemy.engine.create_engine(
    'sqlite://',
    connect_args={'check_same_thread': False},
    poolclass=StaticPool,
)
db_session = sqlalchemy.orm.scoped_session(
    sqlalchemy.orm.sessionmaker(
        autoflush=False,
        bind=engine,
    ),
)
Base = sqlalchemy.orm.declarative_base()
Base.query = db_session.query_property()


class DepartmentModel(Base):
    __tablename__ = 'department'
    id = Column(Integer, primary_key=True)
    name = Column(String)

    @sqlalchemy.ext.hybrid.hybrid_property
    def name_len(self) -> int | None:
        return len(self.name) if self.name is not None else None


Base.metadata.create_all(bind=engine)
try:
    db_session.add_all([
        DepartmentModel(name='Engineering'),
        DepartmentModel(name='Human Resources'),
    ])
    db_session.commit()
finally:
    db_session.remove()


with patch_hybrid_properties():
    class Department(graphene_sqlalchemy.SQLAlchemyObjectType):
        class Meta:
            model = DepartmentModel
            interfaces = (graphene.relay.Node,)


class Query(graphene.ObjectType):
    node = graphene.relay.Node.Field()
    all_departments = graphene_sqlalchemy.SQLAlchemyConnectionField(
        Department.connection,
    )


schema = graphene.Schema(query=Query)

app = flask.Flask(__name__)
app.add_url_rule(
    '/graphql',
    view_func=flask_graphql.GraphQLView.as_view(
        'graphql', schema=schema, graphiql=True,
    ),
)


@app.teardown_appcontext
def shutdown_session(exception=None):
    db_session.remove()


if __name__ == '__main__':
    app.run()
