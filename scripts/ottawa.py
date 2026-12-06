"""Read the city's combined beach/date worksheet, preserving missing observations."""
from datetime import date, timedelta
from io import BytesIO
import math
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from acquire import fetch
from refresh import slug, write

ITEM = 'e5ae84eb794e4dfe85d755013c136b45'
SOURCE = 'https://www.arcgis.com/home/item.html?id=' + ITEM
FILE = 'https://www.arcgis.com/sharing/rest/content/items/' + ITEM + '/data'
NOTICES = 'https://www.ottawapublichealth.ca/clinics-education-and-supports/water-quality-and-safety/beach-water-quality/'
LICENCE = 'https://ottawa.ca/en/city-hall/get-know-your-city/open-data#open-data-licence-version-2-0'
NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'


def cells(row, shared):
    values = {}
    for cell in row.findall(NS+'c'):
        col = re.match('[A-Z]+', cell.attrib['r'])[0]
        kind = cell.get('t','n')
        value = cell.findtext(NS+'v','')
        if kind == 's':
            value = shared[int(value)]
        elif kind == 'inlineStr':
            value = ''.join(cell.itertext())
        elif kind not in ('n','str','e'):
            raise ValueError('Unexpected workbook cell type')
        values[col] = value.strip()
    return [values.get(k,'') for k in 'ABC']


def decode(raw):
    with ZipFile(BytesIO(raw)) as book:
        if sum(x.file_size for x in book.infolist()) > 50_000_000:
            raise ValueError('Review the size of the Ottawa workbook')
        xml = lambda path: ET.fromstring(book.read(path))
        wb = xml('xl/workbook.xml')
        props = wb.find(NS+'workbookPr')
        if props is not None and props.get('date1904','0') not in ('0','false'):
            raise ValueError('Unexpected date origin')
        sheets = [s for s in wb.find(NS+'sheets') if re.fullmatch(r'20\d\d-20\d\d',s.get('name',''))]
        if len(sheets) != 1:
            raise ValueError('Expected one Ottawa multi-year sheet')
        sheet = sheets[0]
        target = next(x.get('Target') for x in xml('xl/_rels/workbook.xml.rels')
                      if x.get('Id') == sheet.get(REL+'id'))
        shared = [''.join(s.itertext()) for s in xml('xl/sharedStrings.xml')] if 'xl/sharedStrings.xml' in book.namelist() else []
        data = xml(target.lstrip('/') if target.startswith('/') else 'xl/'+target).find(NS+'sheetData')
        rows = (cells(r,shared) for r in data)
        rows = (r for r in rows if any(r))
        if next(rows) != ['Date','Beach','GM E. coli']:
            raise ValueError('Ottawa column labels changed')
        groups = {}
        for serial, name, reading in rows:
            day = (date(1899,12,30)+timedelta(days=int(serial))).isoformat()
            if not name or day[:4] < sheet.get('name')[:4] or day[:4] > sheet.get('name')[-4:]:
                raise ValueError('Invalid Ottawa beach or year')
            value = None if reading in ('','-','N/A','Not Open') else float(reading)
            if value is not None and (not math.isfinite(value) or value < 0):
                raise ValueError('Invalid Ottawa result')
            if day in groups.setdefault(name,{}):
                raise ValueError('Duplicate Ottawa beach date')
            groups[name][day] = value
    sites = [dict(name=name,city='Ottawa',authority='Ottawa Public Health',
                  slug='ottawa-'+slug(name)+'-water-quality',rows=sorted(group.items()))
             for name,group in sorted(groups.items())]
    if not sites or any(not any(v is not None for _,v in s['rows']) for s in sites):
        raise ValueError('Empty Ottawa series')
    return dict(sheet=sheet.get('name'),sites=sites)


def collect_ottawa(dest, checked):
    from metro import retain
    data = decode(fetch(FILE))
    data['checked'] = checked
    retain('ottawa.json',data['sites'])
    write(dest/'ottawa.json',data)
