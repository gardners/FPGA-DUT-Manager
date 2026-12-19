#!/usr/bin/env python3
"""Draft JLC rotation corrections for a KiCad-exported JLC CPL (issue 0075).

KiCad's footprint zero orientation differs from JLC's library drawings for
many packages, so a CPL with KiCad's rotations shows parts turned 90/180 deg
in JLC's placement preview. This applies the community correction table that
the kicad-jlcpcb-tools plugin downloads by default
(matthewlai/JLCKicadTools, jlc_kicad_tools/cpl_rotations_db.csv, fetched
2026-12-19), the same way that plugin does: the correction is ADDED to
KiCad's rotation, modulo 360 (top side; bottom parts are refused here, none
of our boards has any).

Usage: jlc_rotfix.py BOM.csv CPL.csv   -> writes CPL-rotfix.csv next to CPL
and prints which footprints were corrected and which are not in the table
(those still need a look in JLC's preview). The original CPL is not touched.
Footprint names come from the JLC BOM's Footprint column.

Only for a CPL that still carries KiCad's raw rotations: the power
half-board (tools/jlc_export.py, ROT_OFFSET empty). The shield, keyboard
sub-board (scripts/fab.py ROT) and front panel (tools/jlc_fab.py
ROTATION_FIX) already apply corrections in their own exporters; running
this on their CPLs would correct twice.
"""
import csv
import os
import re
import sys

# (regex on the footprint name, degrees added), in the table's order; first match wins
# (the plugin prefers the longest match; none of our footprints matches two rows).
TABLE = [
    (r'^R_Array_Convex_', 90), (r'^R_Array_Concave_', 90),
    (r'^SOT-223', 180), (r'^SOT-23', -90), (r'^SOT-89', 180), (r'^TSOT-23', 180),
    (r'^SOT-353', 180), (r'^SOT-363', 180),
    (r'^LQFP-', 270), (r'^TQFP-', 270), (r'^SOP-4_', 0), (r'^SOP-(?!18_)', 270),
    (r'^TSSOP-', 270), (r'^SSOP-', 270), (r'^DFN-', 270), (r'^SOIC-', 270), (r'^SOP-18_', 0),
    (r'^VSSOP-8_3.0x3.0mm_P0.65mm', 270), (r'^VSSOP-8_', 180), (r'^VSSOP-10_', 270),
    (r'^VSON-8_', 270), (r'^TSOP-6', 270), (r'^UDFN-10', 270), (r'^USON-10', 270),
    (r'^TDSON-8-1', 270),
    (r'^CP_EIA-', 180), (r'^CP_Elec_8x5.4', 180), (r'^CP_Elec_8x10.5', 180),
    (r'^CP_Elec_6.3x7.7', 180), (r'^CP_Elec_8x6.7', 180), (r'^CP_Elec_8x10', 180),
    (r'^CP_Elec_10x10', 180),
    (r'^(.*?_|V)?QFN-(16|20|24|28|40)(-|_|$)', 270),
    (r'^PowerPAK_SO-8_Single', 270), (r'^HTSSOP-', 270), (r'^SO-14', -90),
    (r'^TO-277', 90), (r'^SW_SPST_B3', 90), (r'^JST_GH_SM', 180), (r'^JST_PH_S', 180),
    (r'^Diodes_PowerDI3333-8', 270), (r'^SC-74-6', 180), (r'^SOT-143', 180),
    (r'^LED_WS2812B-2020_PLCC4_2.0x2.0mm', 90), (r'^WSON-8-1EP_6x5mm_P1.27mm', -90),
]
# Footprints with no polarity / symmetric outline: no correction needed and nothing to check.
PLAIN = re.compile(r'^(R|C|L)_\d{4}_|^R_\d{4}|^C_\d{4}')


def correction(fp):
    for pat, deg in TABLE:
        if re.match(pat, fp):
            return pat, deg
    return None, 0


def main(bom, cpl):
    fp_of = {}
    for row in csv.DictReader(open(bom, newline='')):
        for ref in row['Designator'].split(','):
            fp_of[ref.strip()] = row['Footprint']
    out = os.path.splitext(cpl)[0] + '-rotfix.csv'
    fixed, unknown = {}, {}
    with open(cpl, newline='') as f, open(out, 'w', newline='') as g:
        r = csv.DictReader(f)
        w = csv.DictWriter(g, fieldnames=r.fieldnames, lineterminator='\n')
        w.writeheader()
        for row in r:
            ref = row['Designator']
            fp = fp_of.get(ref)
            if fp is None:
                sys.exit('%s: %s is in the CPL but not in the BOM' % (cpl, ref))
            if row['Layer'].lower() != 'top':
                sys.exit('%s: %s is on the bottom; bottom-side rules not implemented' % (cpl, ref))
            pat, deg = correction(fp)
            if pat:
                row['Rotation'] = '%g' % ((float(row['Rotation']) + deg) % 360)
                fixed.setdefault((fp, deg), []).append(ref)
            elif not PLAIN.match(fp):
                unknown.setdefault(fp, []).append(ref)
            w.writerow(row)
    print('wrote', out)
    for (fp, deg), refs in sorted(fixed.items()):
        print('  %+4d  %-45s %s' % (deg, fp, ' '.join(refs)))
    for fp, refs in sorted(unknown.items()):
        print('  ????  %-45s %s   (not in the table: check in the preview)' % (fp, ' '.join(refs)))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
