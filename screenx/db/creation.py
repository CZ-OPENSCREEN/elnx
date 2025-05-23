from django.db.backends.postgresql.creation import DatabaseCreation as PostgresDatabaseCreation

class PostgresExtensionsDatabaseCreation(PostgresDatabaseCreation):
    """
    A custom database creation class that creates PostgreSQL extensions
    after the test database is created.
    """

    def _execute_create_test_db(self, cursor, parameters, keepdb=False):
        """
        Execute the CREATE DATABASE statement and create extensions.
        """
        # First, create the database using the parent method
        super()._execute_create_test_db(cursor, parameters, keepdb)

        # If we're keeping an existing database, we don't need to create extensions
        if keepdb and self._database_exists(cursor, parameters["dbname"]):
            return

        # Get the list of extensions to create from settings
        extensions = self.connection.settings_dict.get('TEST', {}).get('CREATE_EXTENSIONS', [])
        if not extensions:
            # Check main settings as fallback
            extensions = self.connection.settings_dict.get('CREATE_EXTENSIONS', [])

        if extensions:
            # We need to connect to the test database to create extensions
            # Save the current database name
            old_db_name = self.connection.settings_dict['NAME']

            # Connect to the test database
            self.connection.settings_dict['NAME'] = parameters["dbname"].strip('"')

            try:
                # Create a new connection to the test database
                with self.connection.cursor() as test_cursor:
                    for extension in extensions:
                        test_cursor.execute(f'CREATE EXTENSION IF NOT EXISTS "{extension}"')
            finally:
                # Restore the original database name
                self.connection.settings_dict['NAME'] = old_db_name
                # Close the connection to the test database
                self.connection.close()
