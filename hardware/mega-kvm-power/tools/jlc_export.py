"""JLC assembly files for a board (0055 round 17e): python3 tools/jlc_export.py half

Reads the generator netlist (<board>.netlist.json: values, footprints, LCSC
fields, BOM/DNP flags) and KiCad's position export (out/<board>-cpl.csv) and
writes:
  out/<board>-jlc-bom.csv  Comment, Designator, Footprint, LCSC  (grouped)
  out/<board>-jlc-cpl.csv  Designator, Mid X, Mid Y, Layer, Rotation
Parts not in the BOM (mounting holes, solder jumpers) and DNP parts are left
out. A part whose LCSC field does not start with a C number (consigned) keeps
an empty LCSC cell and is listed on stderr.

JLC's placement rotation differs from KiCad's for some packages; ROT_OFFSET
holds the corrections we know of (none applied yet: check every package in
CHECK_ROT in JLC's placement preview before ordering).
"""
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROT_OFFSET = {}      # footprint name -> degrees added to KiCad's rotation (fill in after JLC's preview)
CHECK_ROT = ('VQFN-HR', 'PG-TDSON-8', 'SOT-223', 'SOT-89', 'SOT-23', 'D_SMA', 'D_SMC', 'D_SOD-123', 'D_SOD-323',
             'CP_Elec', 'LED_0603', 'MSOP-10', 'MSOP-8', 'SOIC-28W', 'SOIC-8', 'TSSOP-24', 'SSOP-24', 'FXL1040')


def main(which):
    import placement  # noqa: PLC0415  (the board name)
    name = placement.BOARDS[which]['name']
    base = os.path.join(HERE, '..')
    parts = json.load(open(os.path.join(base, name, name + '.netlist.json')))
    keep = {r: p for r, p in parts.items()
            if p['footprint'] and p.get('in_bom', True) and not p.get('dnp')}

    def lcsc(p):
        m = re.match(r'(C\d+)', p.get('fields', {}).get('LCSC', ''))
        return m.group(1) if m else ''

    groups = {}
    for r, p in keep.items():
        key = (p['value'], p['footprint'].split(':')[1], lcsc(p))
        groups.setdefault(key, []).append(r)

    def nat(r):
        m = re.match(r'([A-Z]+)(\d+)', r)
        return (m.group(1), int(m.group(2))) if m else (r, 0)

    out = os.path.join(base, 'out')
    with open(os.path.join(out, name + '-jlc-bom.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC'])
        for (val, fp, lc), refs in sorted(groups.items(), key=lambda kv: nat(sorted(kv[1], key=nat)[0])):
            w.writerow([val, ','.join(sorted(refs, key=nat)), fp, lc])
    consigned = sorted((r for r, p in keep.items() if not lcsc(p)), key=nat)

    rows = list(csv.DictReader(open(os.path.join(out, name + '-cpl.csv'))))
    check = set()
    with open(os.path.join(out, name + '-jlc-cpl.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        for row in sorted(rows, key=lambda r: nat(r['Ref'])):
            ref = row['Ref']
            if ref not in keep:
                continue
            fp = keep[ref]['footprint'].split(':')[1]
            rot = (float(row['Rot']) + ROT_OFFSET.get(fp, 0)) % 360
            w.writerow([ref, '%.3fmm' % float(row['PosX']), '%.3fmm' % float(row['PosY']),
                        'Top' if row['Side'].lower().startswith('top') else 'Bottom', '%g' % rot])
            if any(k in fp for k in CHECK_ROT):
                check.add(fp)
    print('%s: %d BOM lines, %d placements' % (name, len(groups), len(keep)))
    if consigned:
        print('consigned (no LCSC): ' + ' '.join(consigned), file=sys.stderr)
    print('check rotation in the JLC preview: ' + ', '.join(sorted(check)))


if __name__ == '__main__':
    sys.path.insert(0, HERE)
    main(sys.argv[1] if len(sys.argv) > 1 else 'half')
