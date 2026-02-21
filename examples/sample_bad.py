"""Sample Python file with intentional issues for demo purposes."""

import os
import sys
import pickle
import hashlib

# Hardcoded credentials — security issue
DB_HOST = "localhost"
DB_USER = "admin"
DB_PASS = "super_secret_password_123"
SECRET_KEY = "hardcoded-jwt-secret"


def get_user(user_id):
    # SQL injection vulnerability
    import sqlite3
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    query = "SELECT * FROM users WHERE id = " + str(user_id)
    cursor.execute(query)
    return cursor.fetchone()


def hash_password(password):
    # MD5 is cryptographically broken
    return hashlib.md5(password.encode()).hexdigest()


def load_user_data(filepath):
    # Unsafe deserialization
    with open(filepath, "rb") as f:
        return pickle.load(f)


def divide(a, b):
    # No zero-division guard
    return a / b


def process_items(items):
    # Modifying list while iterating
    for item in items:
        if item < 0:
            items.remove(item)
    return items


def read_config():
    # Bare except swallows all errors silently
    try:
        with open("config.json") as f:
            import json
            return json.load(f)
    except:
        pass


class DataProcessor:
    def __init__(self):
        self.data = []
        self.cache = {}

    def add(self, item):
        # O(n) lookup — should use a set for membership checks
        if item not in self.data:
            self.data.append(item)

    def get_stats(self):
        # No null check — crashes on empty data
        total = sum(self.data)
        avg = total / len(self.data)
        return {"total": total, "avg": avg, "count": len(self.data)}

    def fetch_remote(self, url):
        # No timeout on HTTP request
        import urllib.request
        response = urllib.request.urlopen(url)
        return response.read()
