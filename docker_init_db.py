import os
import time
import psycopg2


def main():
    connection = None
    for r in range(10):
        print(f"Connect to DB attempt {r + 1} of 10")
        try:
            connection = psycopg2.connect(
                host=os.environ.get("DATABASE_HOST"),
                user="postgres",
                password=os.environ.get("DATABASE_ROOT_PASSWORD"),
                port=os.environ.get("DATABASE_PORT", "5432"),
                database="postgres"
            )
            connection.autocommit = True
            break
        except psycopg2.OperationalError:
            time.sleep(0.5)

    if connection is None:
        print("Failed to connect to database")
        return

    cursor = connection.cursor()
    cursor.execute(
        "SELECT 1 FROM pg_roles WHERE rolname= %s",
        (os.environ.get("DATABASE_USER"), )
    )
    if not cursor.fetchall():
        print("Create DB user")
        cursor.execute(
            "CREATE ROLE {} LOGIN PASSWORD %s".format(os.environ.get("DATABASE_USER")),
            (os.environ.get("DATABASE_PASSWORD"), )
        )

    cursor.execute(
        "SELECT 1 FROM pg_database WHERE datname = %s",
        (os.environ.get("DATABASE_NAME"), )
    )

    if not cursor.fetchall():
        print("Create database")
        cursor.execute(
            "CREATE DATABASE {} OWNER {}".format(
                os.environ.get("DATABASE_NAME"),
                os.environ.get("DATABASE_USER")
            ),
        )
        dbc = psycopg2.connect(
            host=os.environ.get("DATABASE_HOST"),
            user="postgres",
            password=os.environ.get("DATABASE_ROOT_PASSWORD"),
            port=os.environ.get("DATABASE_PORT", "5432"),
            database=os.environ.get("DATABASE_NAME"),
        )
        dbc.autocommit = True
        dbcursor = dbc.cursor()
        dbcursor.execute(
            "CREATE EXTENSION unaccent"
        )
        if os.environ.get("POSTGRES_EXTENSION_RDKIT"):
            dbcursor.execute(
                "CREATE EXTENSION rdkit"
            )
        dbc.close()
    connection.close()


if __name__ == "__main__":
    main()
