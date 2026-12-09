"""Explicit local-only backup mode; never touches PostgreSQL."""
import os
from pathlib import Path
from secrets import token_urlsafe

def main():
    root = Path(__file__).resolve().parents[1] / '.local-demo'
    root.mkdir(exist_ok=True, mode=0o700)
    secret = root / 'jwt.key'
    if not secret.exists():
        secret.write_text(token_urlsafe(48))
        secret.chmod(0o600)
    os.environ['DATABASE_URL'] = f'sqlite:///{root / "traffic.sqlite3"}'
    os.environ['JWT_SECRET_KEY'] = secret.read_text().strip()
    from database.base import Base
    from database.session import get_engine, get_session_factory
    from database import models
    from scripts.seed import seed
    import uvicorn
    Base.metadata.create_all(get_engine())
    with get_session_factory()() as db:
        seed(db)
    print('LOCAL DEMO (SQLite, separate from PostgreSQL): http://127.0.0.1:8020')
    uvicorn.run('main:app', host='127.0.0.1', port=8020)

if __name__ == '__main__':
    main()
