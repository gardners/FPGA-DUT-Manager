#!/usr/bin/env python3
"""Summarise the unconnected items in a DRC report by net group, and flag
any that involve a pad of a part that is meant to be routed.

  python3 scripts/unrouted.py out/drc.rpt out/netlist.json
"""
import collections
import json
import re
import sys

EXCL = {'HDMI1', 'HDMI2', 'HDMI3', 'HDMI1J', 'HDMI2J', 'HDMI3J', 'EXP', 'BUCK'}   # = route.EXCLUDED_CLUSTERS

rpt, netlist = sys.argv[1], sys.argv[2]
nl = json.load(open(netlist))
excl_refs = {r for r, p in nl.items() if p['cluster'] in EXCL}
blocks = open(rpt).read().split('\n[')
groups = collections.Counter()
bad = []
for b in blocks:
    if not b.startswith('unconnected_items'):
        continue
    nets = re.findall(r'\[([^\]]+)\]', b.split('\n', 1)[1])
    refs = re.findall(r' of (\S+)', b)
    net = nets[0] if nets else '?'
    g = re.sub(r'\d', 'n', net) if not net.startswith('HDMI') else net.split('_')[0] + '_*'
    groups[g] += 1
    if not any(r in excl_refs for r in refs):
        bad.append((net, ' '.join(l.strip() for l in b.split('\n')[2:4])))
total = sum(groups.values())
print('unconnected items: %d' % total)
for g, n in sorted(groups.items(), key=lambda kv: -kv[1]):
    print('  %4d  %s' % (n, g))
print('not involving an excluded (unrouted-by-design) part: %d' % len(bad))
for net, txt in bad:
    print('   ', net, txt)
