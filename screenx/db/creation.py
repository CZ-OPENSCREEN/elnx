from django.db.backends.postgresql.creation import DatabaseCreation as PostgresDatabaseCreation

class PostgresExtensionsDatabaseCreation(PostgresDatabaseCreation):
    """
    A custom database creation class that creates PostgreSQL extensions
    after the test database is created.
    """

    def _execute_create_test_db(self, cursor, parameters, keepdb=False):
        super()._execute_create_test_db(cursor, parameters, keepdb)  # type: ignore  (private method missing in stubs)

        settings = self.connection.settings_dict
        extensions = settings.get('TEST', {}).get('CREATE_EXTENSIONS', [])
        if not extensions:
            # main settings as fallback
            extensions = settings.get('CREATE_EXTENSIONS', [])

        if extensions:

            # at this point, connection is still configured for production DB
            # so we need to do this crazy thing to run the commands against the test database
            # and then revert the config back
            old_db_name = self.connection.settings_dict['NAME']
            self.connection.settings_dict['NAME'] = self._get_test_db_name()  # type: ignore  (private method missing in stubs)

            try:
                with self.connection.cursor() as test_cursor:
                    for extension in extensions:
                        test_cursor.execute(f'CREATE EXTENSION IF NOT EXISTS {self.connection.ops.quote_name(extension)}')
            finally:
                self.connection.settings_dict['NAME'] = old_db_name
                self.connection.close()
