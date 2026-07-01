# DCARA ICE Plan Channel Converter

Converts the Denton County Amateur Radio Association (DCARA) ICE channel
plan master database into various radio-programming-software import
formats (CHIRP, RT Systems, and others as TDL files are added).

## Layout

```
dcaraicedb.csv      Canonical master channel database (source of truth)
tdl/                Transformation Description Files, one per output format
  chirp.tdl
  rtsystems.tdl
  uvpro.tdl
src/
  convert.py         Generic TDL-driven CSV converter (no format-specific code)
output/              Generated CSVs (created by `make`, not checked into git)
Makefile             Builds all formats and zips them up
```

## Usage

```
make            # generate all formats and produce DCARA_ICE_PLAN.zip
make clean      # remove generated output
```

To convert a single format manually:

```
python3 src/convert.py --db dcaraicedb.csv --tdl tdl/chirp.tdl --out output/chirp.csv
```

## Master database columns (dcaraicedb.csv)

| Column       | Meaning                                                  |
|--------------|-----------------------------------------------------------|
| channel      | Channel number                                            |
| name         | Short name                                                |
| longname     | Long name                                                 |
| comment      | Description / comment field                               |
| rx_mhz       | Receive frequency in MHz                                  |
| duplex       | `+`, `-`, or blank (simplex)                               |
| offset_mhz   | Repeater offset in MHz                                    |
| tx_pl        | Transmit CTCSS tone (or `CXR` for carrier squelch, or blank) |
| rx_pl        | Receive CTCSS tone (squelch), or blank                    |

## Adding a new output format

1. Create `tdl/<format>.tdl` describing the output header and field mappings
   (see syntax below, and the existing `chirp.tdl` / `rtsystems.tdl` for examples).
2. Add `<format>` to the `FORMATS` list in the `Makefile`.
3. `make` will pick it up automatically.

No changes to `src/convert.py` should be necessary for a new CSV-based format —
that's the point of the TDL approach.

## TDL (Transformation Description File) syntax

A `.tdl` file is an INI-style file with one `[output]` section and one
`[field:<OutputColumnName>]` section per output column.

```ini
[output]
header = Col1,Col2,Col3

[field:Col1]
source = master_db_column_name

[field:Col2]
source = some_column
expr = <python expression>
```

- `header` (required, in `[output]`) lists the output CSV columns in order;
  every name listed must have a matching `[field:Name]` section.
- `source` documents which master-db column(s) the field reads (informational,
  and used as the passthrough column when no `expr` is given).
- `expr` is a Python expression evaluated with every master-db column
  available as a local variable (by column name), plus helper functions:
  - `calc_tx_freq(rx_mhz, duplex, offset_mhz)` — compute TX frequency from RX + duplex + offset
  - `tone_mode(tx_pl, rx_pl)` — `'TSQL'` if both PLs set, `'Tone'` if only tx_pl set, else `''`
  - `is_numeric(value)` — True if value parses as a float
  - `default_if_blank(value, default)` — value, or default if blank
  - `mhz_to_hz(mhz)` — convert MHz float to integer Hz (e.g. 146.920 → 146920000)
  - `calc_tx_freq_hz(rx_mhz, duplex, offset_mhz)` — like `calc_tx_freq` but returns integer Hz
  - `tone_to_uvpro(pl)` — convert CTCSS tone in Hz to BTECH UV-PRO integer (tone × 100, e.g. 110.9 → 11090); returns 0 for blank/CXR
  - `fnum(value)` — formats a number for CSV output without unnecessary trailing zeros
  - `float(...)`, `int(...)`, `round(...)` — standard Python builtins

If `expr` is omitted, the field simply passes through the first column listed
in `source` unchanged.

## Known source-data discrepancy

Channels 42–46 (220 MHz band) show duplex `-` in the original
`DCARA_ICE_PLAN_6_0_RTSystems.csv` reference file, but `+` in the original
`DCARA_ICE_PLAN_6_0-CHIRP.csv` reference file. The master database
(`dcaraicedb.csv`) currently preserves the RTSystems value (`-`) as-is.
This should be confirmed against the actual DCARA-published ICE plan and
corrected in `dcaraicedb.csv` if `-` is wrong.
