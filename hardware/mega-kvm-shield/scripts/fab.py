#!/usr/bin/env python3
"""JLCPCB assembly files from KiCad's outputs (run by `make fab`).

  python3 scripts/fab.py <pos.csv> <bom-jlcpcb.csv> <outdir> <name>

<pos.csv>: `kicad-cli pcb export pos --format csv --units mm --side both`.
<bom-jlcpcb.csv>: gen_sch.py's BOM (Comment, Designator, Footprint, LCSC
Part #, MPN, Qty, Assembly).

Writes into <outdir>:
  <name>-bom-jlc.csv   Comment, Designator, Footprint, LCSC Part # (the
                       parts JLC places: Assembly SMT and THT)
  <name>-cpl-jlc.csv   Designator, Mid X, Mid Y, Layer, Rotation (same parts)
  <name>-hand.csv      the parts JLC does not place (Assembly HAND: the
                       sockets on the shield underside), to fit by hand
Rotation: KiCad's footprints follow IPC-7351 (pin 1 top left); JLC's part
library often does not. The table below is the usual community correction
set (JLCKicadTools / kicad-jlcpcb-tools); CHECK EVERY PART in JLC's
placement preview before confirming an order: a wrong rotation shows there
as a part turned against its pads.
"""
import csv
import os
import re
import sys

ROT = [  # (footprint regex, degrees added to KiCad's rotation)
    (r'^SOT-23(_|$)', 180),
    (r'^TSOT-23', 180),
    (r'^SOT-223', 180),
    (r'^TSSOP-', 270),
    (r'^VQFN-|^QFN-', 270),
    (r'^VSSOP-8_2\.3x2', 180),
    (r'^USON-10', 270),
    (r'^D_SMB', 180),
]


def corr(fp):
    for rx, d in ROT:
        if re.search(rx, fp):
            return d
    return 0


def main(pos, bom, outdir, name):
    rows = list(csv.DictReader(open(bom)))
    placed, hand = {}, []
    for r in rows:
        refs = [x.strip() for x in r['Designator'].split(',')]
        if r['Assembly'] == 'HAND':
            hand.append(r)
            continue
        for ref in refs:
            placed[ref] = r
    with open(os.path.join(outdir, name + '-bom-jlc.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
        for r in rows:
            if r['Assembly'] != 'HAND':
                w.writerow([r['Comment'], r['Designator'], r['Footprint'], r['LCSC Part #']])
    with open(os.path.join(outdir, name + '-hand.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'MPN', 'Qty'])
        for r in hand:
            w.writerow([r['Comment'], r['Designator'], r['Footprint'], r['LCSC Part #'], r['MPN'], r['Qty']])
    n, missing = 0, set(placed)
    with open(os.path.join(outdir, name + '-cpl-jlc.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        for p in csv.DictReader(open(pos)):
            ref = p['Ref']
            if ref not in placed:
                continue
            missing.discard(ref)
            rot = (float(p['Rot']) + corr(p['Package'])) % 360
            layer = 'Top' if p['Side'].lower().startswith('top') else 'Bottom'
            w.writerow([ref, '%.4fmm' % float(p['PosX']), '%.4fmm' % float(p['PosY']), layer, '%g' % rot])
            n += 1
    if missing:
        sys.exit('%s: in the BOM but not in the position file: %s' % (name, ' '.join(sorted(missing))))
    print('%s: %d placements, %d BOM lines, %d hand-fitted lines' % (name, n, sum(r['Assembly'] != 'HAND' for r in rows),
                                                                    len(hand)))


if __name__ == '__main__':
    main(*sys.argv[1:5])
