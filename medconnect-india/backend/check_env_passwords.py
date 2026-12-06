import getpass
from sqlalchemy.engine import make_url
from app.core.config import settings

checks = [
    ("APP", settings.DATABASE_URL),
    ("MIGRATOR", settings.MIGRATION_DATABASE_URL),
]

for name, url in checks:
    if not url:
        print(f"{name}: URL MISSING")
        continue

    stored_password = make_url(url).password
    entered_password = getpass.getpass(f"Enter {name} password used in direct test: ")

    if stored_password == entered_password:
        print(f"{name}: PASSWORD MATCHES .env")
    else:
        print(f"{name}: PASSWORD DOES NOT MATCH .env")