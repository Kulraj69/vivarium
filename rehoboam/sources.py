"""Public release files for the four stress indicators. No API key required."""
import csv
from datetime import date, datetime
from hashlib import sha256
from io import BytesIO, StringIO
from urllib.request import Request, urlopen
from zipfile import ZipFile
import time

URLS = {
    'economy': 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=ICSA',
    'geopolitics': 'https://www.matteoiacoviello.com/gpr_files/data_gpr_daily_recent.xls',
    'energy': 'https://www.eia.gov/dnav/pet/hist_xls/RBRTEw.xls',
    'supply': 'https://www.newyorkfed.org/medialibrary/research/interactives/gscpi/downloads/gscpi_data.xlsx',
}


def download(url):
    for n in range(3):
        try:
            req = Request(url, headers={'User-Agent':'Rehoboam/1.0 (github.com/Kulraj69/vivarium)'})
            with urlopen(req, timeout=28) as response:
                body = response.read(12_000_001)
            if len(body) > 12_000_000 or not body:
                raise ValueError('unexpected file size')
            return body
        except OSError:
            if n == 2:
                raise
            time.sleep(2**n)


def sheets(data):
    if data.startswith(b'PK'):
        import openpyxl
        with ZipFile(BytesIO(data)) as archive:
            if sum(f.file_size for f in archive.infolist()) > 90_000_000:
                raise ValueError('oversized workbook')
        book = openpyxl.load_workbook(BytesIO(data), read_only=True, data_only=True)
        try:
            return {s.title:list(s.iter_rows(values_only=True, max_col=10, max_row=min(s.max_row or 30000,30000)))
                    for s in book.worksheets[:5]}
        finally:
            book.close()
    if data.startswith(b'\xd0\xcf'):
        import xlrd
        book = xlrd.open_workbook(file_contents=data, on_demand=True)
        def value(cell):
            if cell.ctype == xlrd.XL_CELL_DATE:
                return xlrd.xldate_as_datetime(cell.value, book.datemode)
            return cell.value
        try:
            return {s.name: [tuple(value(c) for c in s.row(i)[:10]) for i in range(min(s.nrows,30000))]
                    for s in book.sheets()[:5]}
        finally:
            book.release_resources()
    text = data.decode('utf-8-sig')
    if text.lstrip().startswith('<'):
        raise ValueError('HTML response instead of series')
    return {'csv': list(csv.reader(StringIO(text)))}


def inspect():
    failed = []
    for key, url in URLS.items():
        try:
            data = download(url)
            for title, rows in sheets(data).items():
                valid = [r for r in rows if any(v is not None and v != '' for v in r)]
                print('SOURCE', key, repr(title), len(valid), sha256(data).hexdigest()[:10])
                for row in valid[:5] + valid[-2:]:
                    print('SAMPLE', key, repr([str(x)[:60] for x in row[:6]]))
        except Exception as exc:
            failed.append(key)
            print('ERROR', key, type(exc).__name__, str(exc)[:100])
    if failed:
        raise SystemExit('Unavailable: '+', '.join(failed))


if __name__ == '__main__':
    inspect()
