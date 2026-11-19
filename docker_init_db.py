import os
import time
import psycopg2
from psycopg2.extensions import quote_ident

def check_password(password: str):
    if not password or password.lower() == "todorandom":
        raise ValueError("Please change the PostgreSQL password. If you have it in your .env, you can run\n"
                         "    perl -pi -e 's/TODOrandom/do { chomp(my $x = qx(openssl rand -base64 39)); $x }/ge' .env")

def main():
    check_password(os.environ["DATABASE_ROOT_PASSWORD"])
    check_password(os.environ["DATABASE_PASSWORD"])
    connection = None
    for r in range(10):
        print(f"Connect to DB attempt {r + 1} of 10")
        try:
            connection = psycopg2.connect(
                host=os.environ["DATABASE_HOST"],
                user="postgres",
                password=os.environ["DATABASE_ROOT_PASSWORD"],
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
        (os.environ["DATABASE_USER"], )
    )
    if not cursor.fetchall():
        print("Create DB user")
        cursor.execute(
            "CREATE ROLE {} LOGIN PASSWORD %s".format(quote_ident(os.environ["DATABASE_USER"], cursor)),
            (os.environ["DATABASE_PASSWORD"], )
        )

    cursor.execute(
        "SELECT 1 FROM pg_database WHERE datname = %s",
        (os.environ.get("DATABASE_NAME"), )
    )

    if not cursor.fetchall():
        print("Create database")
        cursor.execute(
            "CREATE DATABASE {} OWNER {}".format(
                quote_ident(os.environ["DATABASE_NAME"], cursor),
                quote_ident(os.environ["DATABASE_USER"], cursor)
            ),
        )
        dbc = psycopg2.connect(
            host=os.environ["DATABASE_HOST"],
            user="postgres",
            password=os.environ["DATABASE_ROOT_PASSWORD"],
            port=os.environ.get("DATABASE_PORT", "5432"),
            database=os.environ["DATABASE_NAME"],
        )
        dbc.autocommit = True
        dbcursor = dbc.cursor()
        dbcursor.execute(
            "CREATE EXTENSION unaccent"
        )
        dbc.close()
    connection.close()


if __name__ == "__main__":
    main()
