#!/usr/bin/env python3
"""Narrow routed tracks that DRC finds slightly too close to other copper.

  python3 tools/drc_fix.py out/half-drc.rpt mega-kvm-power-half/tracks-half.json

Freerouting's pad shapes and 45-degree geometry are approximations, so a few
of its tracks end up 0.18-0.2 mm from a neighbour (board rule 0.2 mm). For
each clearance violation that involves a stored (routed) track, the track is
narrowed by twice the shortfall plus 10 um, never below 0.2 mm; build and
check again (tools/build_all.sh). Violations that narrowing cannot fix are
listed.
"""
import json
import re
import sys

MIN_W = 0.2

rpt, path = sys.argv[1], sys.argv[2]
data = json.load(open(path))
blocks = re.split(r'\n(?=\[)', open(rpt).read())
changed, left = 0, []
for b in blocks:
    if not b.startswith('[clearance]'):
        continue
    m = re.search(r'clearance ([0-9.]+) mm; actual ([0-9.]+) mm', b)
    need, actual = float(m.group(1)), float(m.group(2))
    short = need - actual
    fixed = False
    for x, y, net, layer, length in re.findall(
            r'@\(([0-9.]+) mm, ([0-9.]+) mm\): Track \[/?([^\]]*)\] on (\S+), length ([0-9.]+) mm', b):
        x, y, length = float(x), float(y), float(length)
        for t in data['tracks']:
            if t['net'] != net or t['layer'] != layer:
                continue
            ln = ((t['a'][0] - t['b'][0]) ** 2 + (t['a'][1] - t['b'][1]) ** 2) ** 0.5
            if abs(ln - length) > 0.002:
                continue
            w = max(MIN_W, round(t['w'] - 2 * short - 0.01, 3))
            if w < t['w']:
                t['w'] = w
                changed += 1
                fixed = True
                break
        if fixed:
            break
    if not fixed:
        left.append(' | '.join(l.strip() for l in b.split('\n')[:4]))
json.dump(data, open(path, 'w'), indent=0)
print('narrowed %d tracks; %d violations need another fix' % (changed, len(left)))
for l in left:
    print('  ' + l)
