# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

Python 3.13 with a `.venv` managed by uv (`uv venv --python 3.13 && uv pip install -r requirements.txt`). `run.sh` uses `.venv/bin/python` directly, so no activation is needed.

```bash
./run.sh              # check all ETFs (requires .env with BASE_URL; copy from .env.example)
./run.sh --limit 5    # check only the first 5 ETFs
./run.sh test         # all unit tests (unittest discover -s tests -t .)
.venv/bin/python -m unittest tests.test_checker.<TestClass>.<test_name>   # single test
```

No linter or build step is configured. Exit code is `0` only when every ETF is `✓`, otherwise `1`.

## Architecture

Pipeline per ETF, orchestrated by `check_etf()` / `main()` in `etf_checker.py`:

1. `scraper/listing.py` parses the provider's listing page into `EtfListing` (ticker, name, URL). `BASE_URL` is deliberately not in the repo; it comes from `.env` via `config.py`.
2. `scraper/details.py` `parse_details()` turns a detail page's HTML into an `EtfDetails` dataclass. `scraper/http_client.py` provides the session with retries/delay/timeouts. It uses requests + BeautifulSoup only: all data is in the server-rendered HTML, so no Playwright. Extraction relies on text labels on the page (e.g. "NAV Per Share as of"), so label changes show up as `MISSING`.
3. `validators/` (REQ-002) are independent of extraction: each module (`nav`, `price`, `duration`, `holdings`, `consistency`) reads only `EtfDetails`, and `validate_etf(details, run_date)` combines them into per-field `Status` values. Shared statuses and date/staleness rules are in `validators/common.py`. Severity order: `INCORRECT` > `NOT_VERIFIABLE` > `VERIFIED`.
4. `utils/result_line.py` formats the single terminal/log line per ETF (REQ-001); `reporting/` holds `EtfRecord` and the CSV/JSON writers.

Key conventions:
- Missing data is never invented: `N/A` on the site → `MISSING`; Portfolio Duration absent (non fixed-income) → `NOT_APPLICABLE` (not an error, shown as `-`, CSV empty, JSON `null`). Negative durations are valid; no fixed value ranges.
- `✓` = `VERIFIED`/`NOT_VERIFIABLE`/`NOT_APPLICABLE`; `✗` = `INCORRECT`/`MISSING`.
- Technical detail goes to the log only (`extra=FILE_ONLY`); the result line is the only per-ETF terminal output.
- The `.log`, `.csv` and `.json` outputs are currently **disabled**; `etf_checker.py` has `TODO` markers (the `log_path` line, the "Write reports" block, and the `write_csv, write_json` import) to re-enable them.
- Requirements live in `docs/requirements/` (REQ-001 result line, REQ-002 validations); keep them in sync with behavior changes.
- Tests are in a single file, `tests/test_checker.py`, and use HTML-fixture helpers (e.g. `overview_row`) with a fixed `RUN_DATE`.

Settings (`REQUEST_TIMEOUT`, `REQUEST_DELAY`, `MAX_RETRIES`, `REPORTS_DIR`, `LOG_LEVEL`, `MAX_DATA_AGE_BUSINESS_DAYS`) are env-driven via `config.py`; see README for defaults.
