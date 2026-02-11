from peewee import (
    SqliteDatabase, Model, CharField, IntegerField, 
    DateTimeField, ForeignKeyField, TextField
)
import datetime
from config import DB_NAME

db = SqliteDatabase(DB_NAME)

class BaseModel(Model):
    class Meta:
        database = db

class User(BaseModel):
    telegram_id = IntegerField(unique=True)
    username = CharField(null=True)
    full_name = CharField(null=True)

class SearchHistory(BaseModel):
    user = ForeignKeyField(User, backref='history')
    command = CharField()
    query = CharField(null=True)
    result_summary = TextField(null=True)
    timestamp = DateTimeField(default=datetime.datetime.now)

def initialize_db():
    with db:
        db.create_tables([User, SearchHistory])

def save_user(telegram_id, username, full_name):
    user, created = User.get_or_create(
        telegram_id=telegram_id,
        defaults={'username': username, 'full_name': full_name}
    )
    if not created:
        user.username = username
        user.full_name = full_name
        user.save()
    return user

def add_history(user, command, query=None, result_summary=None):
    return SearchHistory.create(
        user=user,
        command=command,
        query=query,
        result_summary=result_summary
    )

def get_user_history(user, limit=10):
    return SearchHistory.select().where(SearchHistory.user == user).order_by(SearchHistory.timestamp.desc()).limit(limit)
