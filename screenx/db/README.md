# Custom Database Backend for PostgreSQL Extensions

This directory contains a custom database backend that extends Django's PostgreSQL backend to create PostgreSQL extensions when the test database is created.

## How It Works

The custom database backend overrides Django's `DatabaseCreation` class to create PostgreSQL extensions immediately after the test database is created, before migrations run. This ensures that the extensions are available for all database operations during testing.

## Files

- `creation.py`: Contains the `PostgresExtensionsDatabaseCreation` class that extends Django's PostgreSQL `DatabaseCreation` class to create extensions.
- `backends/postgresql/base.py`: Contains the `DatabaseWrapper` class that extends Django's PostgreSQL `DatabaseWrapper` class to use our custom `DatabaseCreation` class.

## Configuration

To use this custom database backend, set the `ENGINE` setting in your database configuration to `'screenx.db.backends.postgresql'` instead of `'django.db.backends.postgresql_psycopg2'`:

```python
DATABASES = {
    'default': {
        # ... other settings ...
        'ENGINE': 'screenx.db.backends.postgresql',
        'CREATE_EXTENSIONS': [
            'rdkit',
            'unaccent'    # For accent-insensitive text search
        ],
        'TEST': {
            # ... other test settings ...
            'CREATE_EXTENSIONS': [
                'rdkit',
                'unaccent'    # For accent-insensitive text search
            ]
        }
    }
}
```

The `CREATE_EXTENSIONS` setting specifies the PostgreSQL extensions to create. You can set this at the database level or in the `TEST` settings. If both are specified, the `TEST` settings take precedence for test databases.
