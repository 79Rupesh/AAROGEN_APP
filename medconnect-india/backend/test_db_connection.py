
from sqlalchemy import create_engine, text
from app.core.config import settings

def main():
    connections = [
        ("APP", settings.DATABASE_URL),
        ("MIGRATOR", settings.MIGRATION_DATABASE_URL),
    ]

    for name, url in connections:
        engine = create_engine(url, connect_args={"connect_timeout": 5})

        try:
            with engine.connect() as connection:
                result = connection.execute(
                    text("SELECT current_user, current_database()")
                )
                print(name, "CONNECTED:", result.fetchone())

        except Exception as error:
            print(name, "FAILED:", type(error).__name__)

        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
