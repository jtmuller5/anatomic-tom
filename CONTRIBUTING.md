# Reporting a mistake or improving a record

Open an issue with the muscle id, the field you think is wrong, what it should say, and where you read it. A
page number or a link is what lets us check it.

To change a record yourself:

1. Edit `data/records/<region>/<id>.toml`. [docs/ADDING-REGIONS.md](docs/ADDING-REGIONS.md) explains the format.
   Don't edit the JSON under `data/atlas/muscles/`: it is generated.
2. Run `npm ci` once. Then run `uv run python tools/make_records.py`, then `uv run python -m atlas manifest`, then
   `uv run python tools/make_credits.py`.
3. Run `uv run --group mesh pytest -q`.

Write the fact in your own words. Don't paste sentences from a book or a page, and don't add anything from a
source whose terms don't allow it to be passed on. By sending a change you agree to license it under MIT (code)
or CC BY 4.0 (data).

Without saved copies of the sources, the tools check the format of a record but not whether the source says what
the record says. Some tests skip for that reason.
