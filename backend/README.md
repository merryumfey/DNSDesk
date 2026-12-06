# DNSDesk Backend Setup Guide
This guide helps you set up the DNSDesk backend on your own laptop. Each team member runs their own local PostgreSQL — the database is never shared over the network.
### Step 1: Clone the repo
```bash
git clone <your-repo-url>
cd <repo-folder>/backend
```
### Step 2: Create a virtual environment
The following command creates a virtual environment named .venv in the current directory. A virtual environment keeps its own copy of Python and installed libraries, isolated from your system-wide Python.
#### macOS/Linux:
```bash
python3 -m venv .venv 
source .venv/bin/activate        # to activate  
```
#### Windows:
```bash
python -m venv .venv 
.venv\Scripts\Activate.ps1       # to activate
```
### Step 3. Install dependencies:
```bash
pip install -r requirements.txt
```
### Step 4: Install PostgreSQL 16
#### macOS/Linus:
```bash
brew install postgresql@16
brew services start postgresql@16
```
#### Windows:
1.	Download the installer from https://www.postgresql.org/download/windows/
2.	Run it, choose PostgreSQL 16, and set a password for the  postgres  superuser when prompted (remember it).
3.	After install, PostgreSQL usually starts automatically as a Windows service. If not, open “Services” (Win+R →  services.msc ), find “postgresql-x64-16”, and start it.
### Step 5: Create the database and user
#### macOS/Linux:
```bash
psql postgres
```
Then inside psql:
```sql
CREATE USER dnsdesk_user WITH PASSWORD 'your_password_here';
CREATE DATABASE dnsdesk OWNER dnsdesk_user;
\q
```
#### Windows:
Open “SQL Shell (psql)” from the Start Menu (or run  psql -U postgres  in a terminal). It will prompt for the postgres password you set during install. Then run the same SQL:
```sql
CREATE USER dnsdesk_user WITH PASSWORD 'your_password_here';
CREATE DATABASE dnsdesk OWNER dnsdesk_user;
\q
```
### Step 6: Create your `.env` file
In the `backend/` folder, create a file named `.env` (no extension). Never commit this file; it must stay in `.gitignore`.
Use `.env.example` as template.
The `change-me` fields must match across both laptops so tokens and encrypted data work on either machine.
`DATABASE_URL` uses your own password (the one you set in Step 5).
### Step 7: Create the database tables
From the `backend/` folder (with the `.venv` active), run:
```bash
python -c "import models, database; database.Base.metadata.create_all(bind=database.engine)"
```
This creates the  users ,  user_records , and  dns_records  tables from  models.py .
### Step 8: Run the backend
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
You should see something like `Uvicorn running on http://0.0.0.0:8000`
## Notes
- `.env` is never committed.
- PostgreSQL must be running locally on port 5432.
