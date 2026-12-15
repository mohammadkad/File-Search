# FileSearch

Flask app that searches **file names and file contents** in a folder for one or more
keywords / regular expressions, in **English and Persian (RTL)**.
Every file family has its own reader module, you choose which modules run, and every hit
shows *where* it was found (page, sheet, row, column, table, field, slide, line, JSON path …),
highlighted in a wide three-pane UI (settings · results · verbose detail).

## Run

    pip install -r requirements.txt
    python app.py                # http://127.0.0.1:5000
    python app.py --port 8080

Optional programs: **Tesseract** (image OCR) and **LibreOffice** (legacy .doc/.xls/.ppt).
For Persian OCR run once: `python get_persian_ocr.py` (downloads `fas.traineddata` into `./tessdata`), then restart.

> The page can browse and read any file the server user can read. Keep the default
> `127.0.0.1` unless you are on a trusted network.

## Reader modules (`readers/`)

| Module | Files | What is searched / reported |
|---|---|---|
| text_reader | txt md log html xml yaml ini source code … (+ unknown extensions that look like text) | line number + surrounding lines; UTF‑8/16 and Windows‑1256 auto‑detected |
| json_reader | json jsonl geojson har … | key names and values with their JSON path (`$.customer.tags[1]`) |
| csv_reader | csv tsv | header names, every cell: row / column / cell |
| excel_reader | xlsx xlsm xls xlsb | metadata, sheet names (incl. hidden), headers, every cell, row context |
| word_reader | docx docm (doc via LibreOffice) | page ≈, heading, paragraph, tables (row/column), headers, footers, footnotes, comments, text boxes, properties |
| powerpoint_reader | pptx (ppt via LibreOffice) | slide, shape, tables, grouped shapes, speaker notes |
| odf_reader | odt ods odp | paragraphs, headings, sheets, tables, slides |
| rtf (text_reader.py) | rtf | text (Unicode escapes + code pages decoded) |
| pdf_reader | pdf | text layer per page; metadata; Persian visual‑order text is rebuilt into logical order; scanned pages OCR'd when OCR is on |
| database_readers | mdb accdb (Access), sqlite db3 | **table names, field names and every record** (table / field / row) |
| ocr_reader | png jpg tiff bmp gif webp … | Tesseract OCR; hit shows the recognised line and a red box on the image |

File and folder **names** are matched separately from contents.

## Matching

* One keyword per line. Modes: regular expression (default), plain text, whole word.
* "Any" or "All keywords in a file".
* Persian/Arabic normalisation (on by default): `ی=ي`, `ک=ك`, `۱۲۳=١٢٣=123`, diacritics, ZWNJ and tatweel ignored.
  Highlights always line up with the original text.
* Each keyword gets its own highlight colour; click a keyword chip to filter by it.

## UI

* Short snippet per hit; click a hit for the full text, location chips, context lines/cells and (PDF / image) a page preview.
* `j` / `k` or ↓ / ↑ move between hits. Drag the two splitters to resize panes. EN / فارسی switch flips the whole layout to RTL.
* Export all hits as CSV (opens correctly in Excel with Persian text). The warnings button lists unreadable or skipped files.

## Adding a reader

Create a class in `readers/` with `key`, `label`, `exts` and a `units(path, opts)` generator
that yields `Unit(loc={...}, text="...", ctx=callable_or_None)`, then add it to `READERS` in
`readers/__init__.py`. The engine, highlighting, UI chips and module checkbox come for free.

## Author

- Mohammad Kadkhodaei + Claude
- https://github.com/mohammadkad
