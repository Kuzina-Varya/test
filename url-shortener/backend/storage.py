import psycopg


class PostgresLinks:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

    def initialize(self) -> None:
        with psycopg.connect(self.dsn) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS short_links (
                    short_code varchar(8) PRIMARY KEY,
                    long_url text NOT NULL
                )
                """
            )

    def insert(self, short_code: str, long_url: str) -> bool:
        with psycopg.connect(self.dsn) as connection:
            return connection.execute(
                """
                INSERT INTO short_links (short_code, long_url) VALUES (%s, %s)
                ON CONFLICT (short_code) DO NOTHING
                """,
                (short_code, long_url),
            ).rowcount == 1

    def get(self, short_code: str) -> str | None:
        with psycopg.connect(self.dsn) as connection:
            row = connection.execute(
                "SELECT long_url FROM short_links WHERE short_code = %s",
                (short_code,),
            ).fetchone()
            return row[0] if row else None
