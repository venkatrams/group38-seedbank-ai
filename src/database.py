import sqlite3
from pathlib import Path

def connect(path='seedbank.db'):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db

def initialize(db):
    db.executescript((Path(__file__).resolve().parents[1]/'data'/'schema.sql').read_text())
