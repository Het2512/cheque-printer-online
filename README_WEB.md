# ChequeFlow Web Starter

## Run locally (Windows)
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn webapp:app --reload
```
Open http://127.0.0.1:8000

## Cheque printing
The web app generates a PDF with a 202 x 92 mm page. Open the PDF and print using Actual size / 100% (not Fit to page). First print on ordinary paper and compare against the cheque stock held against a light source. Adjust horizontal and vertical offsets.

IMPORTANT: The field positions in this starter are generic placeholders, not a bank-specific template. Do not print on a real cheque until the alignment, payee/date/amount positions, bank requirements, and printer feed direction have been checked. This software does not verify account ownership or cheque validity and must only be used with cheque leaves you are authorised to use.

For online deployment, use a persistent database volume or managed PostgreSQL and add authentication before using real cheque details. This starter currently uses SQLite for local development.
