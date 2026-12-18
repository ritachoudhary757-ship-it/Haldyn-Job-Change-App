# Haldyn Digital Job Change Card - starter MVP

## Run on Windows / VS Code
1. Install Python 3.11 or 3.12.
2. Open this folder in VS Code.
3. Terminal commands:
   py -m venv .venv
   .venv\\Scripts\\activate
   pip install -r requirements.txt
   py app.py
4. Browse to http://127.0.0.1:5000/admin/setup and create first admin.
5. Login; use Add User to create accounts.

## Online deployment
Use managed PostgreSQL and set DATABASE_URL. Set a strong SECRET_KEY. Render build command: pip install -r requirements.txt; start command: gunicorn app:app. Do not use SQLite on an ephemeral cloud host for official records. Set backups and test restoring them.

This is a starter MVP, not production-hardened. It includes login, line dashboard, manual job card, current job switching, and searchable history. Before plant-wide use, add audit logs, approval/edit workflow, backups, and security review. Verify field labels against the approved paper card.
