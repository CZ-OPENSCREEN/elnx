from django.db.backends.postgresql.base import DatabaseWrapper as PostgresDatabaseWrapper
from screenx.db.creation import PostgresExtensionsDatabaseCreation

class DatabaseWrapper(PostgresDatabaseWrapper):
    """
    A custom database wrapper that uses our custom DatabaseCreation class.
    """
    creation_class = PostgresExtensionsDatabaseCreation
