# ChequeFlow

Prototype for bulk cheque preparation workflows. Simulation only: no real cheques, bank data or printers.

## Run on Windows (Python 3.11+)

    py -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python main.py

Tests: `python -m unittest discover -v`

The database is created at `data/chequeflow.db` on first launch.

## Progress
- [x] Phase 1: setup, database, main window, sidebar
- [ ] Phase 2: dashboard and sample data
- [ ] Phase 3: Excel/CSV import and validation
- [ ] Phase 4: payments and batches
- [ ] Phase 5: preview and simulation
- [ ] Phase 6: reports, exports, settings
- [ ] Phase 7: testing and documentation
