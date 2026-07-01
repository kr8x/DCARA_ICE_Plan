#!/usr/bin/env python3
"""
Generic channel-database converter.

Reads a master channel database CSV (dcaraicedb.csv) and a Transformation
Description Language file (*.tdl) describing how to map source columns to
an output CSV format. Writes the resulting output CSV.

Usage:
    convert.py --db dcaraicedb.csv --tdl rtsystems.tdl --out output/rtsystems.csv
"""

import argparse
import configparser
import csv
import sys


# ---------------------------------------------------------------------------
# Helper functions available inside TDL "expr" expressions.
# Add new helpers here as new transformation needs arise.
# ---------------------------------------------------------------------------

def calc_tx_freq(rx_mhz, duplex, offset_mhz):
    """Given an RX frequency, duplex sign (+/-/''), and offset, return TX freq."""
    rx = float(rx_mhz) if rx_mhz else 0.0
    off = float(offset_mhz) if offset_mhz else 0.0
    if duplex == '-':
        return round(rx - off, 4)
    elif duplex == '+':
        return round(rx + off, 4)
    else:
        return rx


def tone_mode(tx_pl, rx_pl):
    """CHIRP-style Tone field: TSQL if both PLs set, Tone if only tx_pl set, '' otherwise."""
    tx_pl = (tx_pl or '').strip()
    rx_pl = (rx_pl or '').strip()
    if is_numeric(tx_pl) and is_numeric(rx_pl):
        return 'TSQL'
    elif is_numeric(tx_pl):
        return 'Tone'
    else:
        return ''


def is_numeric(value):
    value = (value or '').strip()
    if not value:
        return False
    try:
        float(value)
        return True
    except ValueError:
        return False


def default_if_blank(value, default):
    value = (value or '').strip()
    return value if value else default


def fnum(value):
    """Format a number for CSV output: integers print without trailing .0,
    decimals keep only as much precision as needed (no trailing zeros)."""
    f = float(value)
    if f == int(f):
        return str(int(f))
    # Strip trailing zeros but keep at least one decimal digit if fractional
    s = f"{f:.4f}".rstrip('0').rstrip('.')
    return s


def mhz_to_hz(mhz):
    """Convert a MHz value (float or string) to integer Hz."""
    return int(round(float(mhz) * 1_000_000))


def calc_tx_freq_hz(rx_mhz, duplex, offset_mhz):
    """Calculate TX frequency from RX + duplex + offset, return integer Hz."""
    return mhz_to_hz(calc_tx_freq(rx_mhz, duplex, offset_mhz))


def tone_to_uvpro(pl):
    """Convert a CTCSS tone in Hz (e.g. '110.9') to BTECH UV-PRO integer format
    (tone_hz * 100, so 110.9 -> 11090). Returns 0 if pl is blank/non-numeric/CXR."""
    pl = (pl or '').strip()
    if not pl or not is_numeric(pl):
        return 0
    return int(round(float(pl) * 100))


HELPERS = {
    'calc_tx_freq': calc_tx_freq,
    'calc_tx_freq_hz': calc_tx_freq_hz,
    'mhz_to_hz': mhz_to_hz,
    'tone_to_uvpro': tone_to_uvpro,
    'tone_mode': tone_mode,
    'is_numeric': is_numeric,
    'default_if_blank': default_if_blank,
    'float': float,
    'int': int,
    'round': round,
    'fnum': fnum,
}


# ---------------------------------------------------------------------------
# TDL parsing
# ---------------------------------------------------------------------------

class TdlField:
    def __init__(self, name, source, expr):
        self.name = name
        self.source = [s.strip() for s in source.split(',')] if source else []
        self.expr = expr

    def evaluate(self, row):
        local_vars = dict(HELPERS)
        # Expose every master-db column to the expression by name.
        for key, value in row.items():
            local_vars[key] = value
        if self.expr:
            try:
                return eval(self.expr, {'__builtins__': {}}, local_vars)
            except Exception as exc:
                raise RuntimeError(
                    f"Error evaluating field '{self.name}' expr={self.expr!r}: {exc}"
                )
        elif self.source:
            # No expr: pass the first source column through unchanged.
            return row.get(self.source[0], '')
        else:
            return ''


class Tdl:
    def __init__(self, path):
        cp = configparser.ConfigParser()
        # Preserve case in option names (field names are case-sensitive output headers)
        cp.optionxform = str
        cp.read(path)

        if 'output' not in cp:
            raise ValueError(f"{path}: missing required [output] section")

        header_line = cp['output'].get('header', '')
        self.header = [h.strip() for h in header_line.split(',')]

        self.fields = []
        for section in cp.sections():
            if section.startswith('field:'):
                field_name = section.split(':', 1)[1]
                source = cp[section].get('source', '')
                expr = cp[section].get('expr', '')
                self.fields.append(TdlField(field_name, source, expr))

        field_names = {f.name for f in self.fields}
        missing = [h for h in self.header if h not in field_names]
        if missing:
            raise ValueError(
                f"{path}: header column(s) {missing} have no matching [field:...] section"
            )

        self.fields_by_name = {f.name: f for f in self.fields}

    def render_row(self, row):
        return [str(self.fields_by_name[h].evaluate(row)) for h in self.header]


# ---------------------------------------------------------------------------
# Main conversion
# ---------------------------------------------------------------------------

def load_master_db(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        return list(reader)


def convert(db_path, tdl_path, out_path):
    rows = load_master_db(db_path)
    tdl = Tdl(tdl_path)

    with open(out_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(tdl.header)
        for row in rows:
            writer.writerow(tdl.render_row(row))

    print(f"Wrote {len(rows)} rows to {out_path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', required=True, help='Path to master channel database CSV')
    parser.add_argument('--tdl', required=True, help='Path to transformation description file')
    parser.add_argument('--out', required=True, help='Path to write output CSV')
    args = parser.parse_args()

    try:
        convert(args.db, args.tdl, args.out)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
