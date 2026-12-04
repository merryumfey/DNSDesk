# DNSDesk Backend

FastAPI backend for DNSDesk. Runs locally on port 8000.

## Setup

1. Create and activate a virtual environment:

```bash
# Creates a virtual environment named venv in the current folder.
# -m tells Python to run the venv module as a script.
# A virtual environment keeps its own copy of Python and installed
# libraries, isolated from your system-wide Python.
python -m venv venv    
# Activate it.                            
source venv/bin/activate   # Mac/Linux
# venv\Scripts\activate    # Windows
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create a  `.env`  file in this folder. Copy the keys from  `.env.example`  and fill in your own values.

4. Start the server:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

## Notes

- `.env` is never committed.
- PostgreSQL must be running locally on port 5432.