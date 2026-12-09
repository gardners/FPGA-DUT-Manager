"""Hand-fitted THT parts of the half-board (0055 round 17f): JLC assembles SMD
only; the owner fits these, bought from DigiKey. Looked up on digikey.com on
2026-12-09 (USD, unit price at qty 1 and qty 10); None = to look up.

Key: footprint name (the part after the library) -> part data.  Footprints
not listed here but matched by THT_LIBS are THT too and must be added.
"""

THT_LIBS = ('Connector_JST:', 'Connector_Molex:', 'TerminalBlock_Phoenix:', 'Fuse:FuseHolder', 'Connector:Banana',
            'Connector:FanPinHeader', 'Connector_BarrelJack:', 'Connector_PinHeader_2.54mm:',
            'mega-kvm-power:Molex_8981', 'mega-kvm-power:TE_MATE-N-LOK', 'mega-kvm-power:Phoenix_MKDS', 'mega-kvm-power:Molex_PCIe')


def is_tht(footprint):
    return footprint.startswith(THT_LIBS)


# board side: footprint -> (description, manufacturer, MPN, DigiKey PN, price qty1, price qty10, notes)
BOARD = {
    'FuseHolder_Blade_ATO_Littelfuse_FLR_178.6165': ('ATO blade fuse holder, PCB, 30 A', 'Littelfuse', '178.6165.0002',
                                                    'WK6265-ND', 5.72, 4.379, 'footprint is drawn for this part; ATO fuses 25/15/10 A on the cable-side list'),
    'Phoenix_MKDS-5-2-9.52_1x02_P9.52mm_Horizontal': ('IN1 input terminal, 2-pole PCB screw terminal 9.5 mm, 30 A (UL), '
                                                     'AWG 24-10 / 0.2-6 mm2; the panel banana sockets are wired to it',
                                                     'Phoenix Contact', '1714971 (MKDS 5/ 2-9,5)', '277-1271-ND', 1.91, 1.323,
                                                     'footprint from Phoenix drawing 00866522/02 (9.52 mm, '
                                                     'drill 1.4 mm); on the rear edge (round 17h)'),
    'Molex_PCIe_455860005_2x04_P4.20mm_Horizontal': ('PCIe 8-pin input header, right angle, PCIe keyed, board lock',
                                                            'Molex', '0455860105 (Mini-Fit Jr PCI Express, 45586, matte tin "MS", '
                                                            'PCIe-CEM compliant per drawing note 15)',
                                                            'not listed at DigiKey (2026-12-09)', None, None,
                                                            'owner: tin is fine. Same drawing 455860000-SD rev A4 and '
                                                            'footprint as 455860005 (plating option only: GS gold vs MS '
                                                            'tin). Not at DigiKey or LCSC; Mouser/Octopart unreachable from '
                                                            'here: check Mouser/Arrow. Fallback: 0455860005 (gold, '
                                                            '0455860005-ND, $4.94 / $4.198, 3,406 in stock)'),
    'TE_MATE-N-LOK_350211-1_1x04_P5.08mm_Vertical': ('drive-power 4-pin header (mates a PC PSU 5.25-inch drive plug), 12 A',
                                                     'TE Connectivity', '350211-1 (Commercial MATE-N-LOK)', 'A1212-ND',
                                                     1.56, 1.327, 'footprint from TE drawing 350211 (1.78 mm holes, no '
                                                     'pegs). DigiKey stock 0 on 2026-12-09 (100 due 22-Jan-2027)'),
    'Molex_Mini-Fit_Jr_5566-02A_2x01_P4.20mm_Vertical': ('Mimas 12 V outlet, Mini-Fit Jr 2-pin vertical', 'Molex',
                                                         '0039281023 (5566-02A)', 'WM3800-ND', 0.63, 0.539,
                                                         'footprint drawn for 5566-02A'),
    'JST_VH_B2P-VH_1x02_P3.96mm_Vertical': ('5 V outlet, JST VH 2-pin vertical', 'JST', 'B2P-VH(LF)(SN)', '455-1639-ND',
                                            0.16, 0.134, 'footprint drawn for this part'),
    'JST_PH_B3B-PH-K_1x03_P2.00mm_Vertical': ('3V3 IN / 3V3 OUT I2C, JST PH 3-pin vertical', 'JST', 'B3B-PH-K-S(LF)(SN)',
                                              '455-1705-ND', 0.16, 0.136, ''),
    'JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical': ('5V IN I2C, JST PH 4-pin vertical', 'JST', 'B4B-PH-K-S(LF)(SN)',
                                              '455-1706-ND', 0.20, 0.166, ''),
    'JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical': ('master rocker, JST XH 3-pin vertical', 'JST', 'B3B-XH-A(LF)(SN)',
                                              '455-2248-ND', 0.13, 0.11, ''),
    'TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal': ('12 V DUT screw terminal, 2-pole 5.08 mm',
                                                                      'Phoenix Contact', '1715721 (MKDS 1,5/2-5,08)',
                                                                      '277-1263-ND', 1.16, 0.955,
                                                                      'genuine part for this footprint (13.5 A)'),
    'FanPinHeader_1x04_P2.54mm_Vertical': ('4-pin PWM fan header', 'Molex', '0470531000 (47053-1000)', 'WM4330-ND',
                                           0.56, 0.479, ''),
    'BarrelJack_CUI_PJ-102AH_Horizontal': ('GS105 12 V barrel jack 2.0/5.5 mm', 'Same Sky (CUI)', 'PJ-102AH',
                                           'CP-102AH-ND', 0.83, 0.702, 'footprint drawn for this part'),
    'PinHeader_1x02_P2.54mm_Vertical': ('ID jumper header 1x2 2.54 mm (+ shunt)', 'any (e.g. Sullins PEC02SAAN)',
                                        'PEC02SAAN', 'to look up', 0.10, None,
                                        'shunts: any 2.54 mm jumper (e.g. Sullins QPC02SXGN-RC)'),
}

# cable side (the owner's looms; not on the board)
CABLE = [
    ('JST VH 2-pin housing (5 V outlets)', 'JST', 'VHR-2N', 'to look up', 2, 'per 5 V lead; crimps SVH-21T-P1.1 (18-22 AWG)'),
    ('JST VH crimp', 'JST', 'SVH-21T-P1.1', 'to look up', 4, ''),
    ('JST PH 3-pin housing (3.3 V chain)', 'JST', 'PHR-3', 'to look up', 2, 'both ends of each chain cable; crimps SPH-002T-P0.5S'),
    ('JST PH 4-pin housing (5V IN)', 'JST', 'PHR-4', 'to look up', 1, 'Arduino end is Dupont/whatever the Arduino needs'),
    ('JST PH crimp', 'JST', 'SPH-002T-P0.5S', 'to look up', 10, '24-30 AWG'),
    ('JST XH 3-pin housing (rocker lead)', 'JST', 'XHP-3', 'to look up', 1, 'crimps SXH-001T-P0.6'),
    ('JST XH crimp', 'JST', 'SXH-001T-P0.6', 'to look up', 3, ''),
    ('Mini-Fit Jr 2-pin receptacle (Mimas lead)', 'Molex', '0039012020 (5557-02R)', 'to look up ($0.27)', 1,
     'both ends if the shield side is also Mini-Fit; crimps 0039000039 (18-24 AWG, $0.17)'),
    ('Mini-Fit Jr crimp', 'Molex', '0039000039', 'to look up', 2, ''),
    ('2.0/5.5 mm barrel plug lead (GS105)', 'any', 'male-male 5.5/2.1 lead', 'to look up', 1, 'only on the half that powers the GS105'),
    ('4 mm panel-mount banana sockets, red + black (front panel)', 'local (Jaycar or similar)', 'owner choice', 'local, owner', 2,
     'wired to J50 with 10-12 AWG (4-6 mm2): ring lug on the socket stud, bootlace ferrule into the terminal'),
    ('bootlace ferrules 4-6 mm2 + ring lugs for the banana studs', 'any', '', 'local, owner', 4, ''),
    ('ATO blade fuses 25 / 15 / 10 A', 'any', '', 'local, owner', 3, 'one each for F1/F2/F3'),
]
