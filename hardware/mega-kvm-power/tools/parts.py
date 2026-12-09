"""Shared part definitions: lib_id, footprint and sourcing fields.

LCSC numbers marked in BOM_NOTES were looked up on 2026-11-27 or are the
usual JLCPCB basic parts; re-check stock when ordering.
"""

FP_R = 'Resistor_SMD:R_0603_1608Metric'
FP_R1206 = 'Resistor_SMD:R_1206_3216Metric'
FP_C = 'Capacitor_SMD:C_0603_1608Metric'
FP_C1206 = 'Capacitor_SMD:C_1206_3216Metric'
FP_LED = 'LED_SMD:LED_0603_1608Metric'

# value -> LCSC (JLC basic unless noted)
LCSC_R = {'0R': 'C21189', '100R': 'C22775', '10k': 'C25804', '100k': 'C25803', '4k7': 'C23162', '1k': 'C21190', '20k': 'C4184',
          '75k': 'C23242', '47k': 'C25819', '953': 'C2933268',
          # 0055 round 17e (JLC assembly), jlcsearch 2026-12-09: UNI-ROYAL 0603WAF / 1206W4F series (C4216, C22809
          # basic; the rest extended). jlcsearch shows no stock figure for these standard parts.
          '665': 'C23096', '14k7': 'C22874', '113k': 'C22862', '33k': 'C4216', '1M27': 'C166902',
          '33k2': 'C23003', '392k': 'C23152', '15k': 'C22809', '47R': 'C17969',
          # round 17f: JLC basic values (UNI-ROYAL 0603WAF / 1206W4F)
          '680': 'C23228', '4k99': 'C23046', '56k': 'C23206', '120k': 'C25808', '470k': 'C23178', '100R1206': 'C17901'}
# capacitors by value, or (value, footprint) where the package changes the part (all JLC basic, 50 V X7R/X5R)
LCSC_C = {'100n': 'C14663', '2n2': 'C1604', '4n7': 'C53987', '1n': 'C1588', '10n': 'C57112', '22n': 'C21122',
          '3n3': 'C1613', ('1u', FP_C): 'C15849', ('1u', FP_C1206): 'C1848', ('10u', FP_C1206): 'C13585'}


def r(value, tol='1%'):
    return dict(lib='Device:R', fp=FP_R, value=value,
                fields={'LCSC': LCSC_R.get(value, 'TBD (%s, JLC basic if stocked)' % tol), 'Tolerance': tol})


def c(value, volt='25V', fp=FP_C):
    return dict(lib='Device:C', fp=fp, value=value,
                fields={'LCSC': LCSC_C.get((value, fp), LCSC_C.get(value, 'TBD (X7R %s)' % volt)), 'Voltage': volt})


EFUSE_L = dict(lib='mega-kvm-power:TPS259470', fp='mega-kvm-power:Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm',
               value='TPS259470LRPWR', fields={'LCSC': 'C3662793', 'MPN': 'TI TPS259470LRPWR'})
EFUSE_A = dict(lib='mega-kvm-power:TPS259470', fp='mega-kvm-power:Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm',
               value='TPS259470ARPWR', fields={'LCSC': 'C3662799', 'MPN': 'TI TPS259470ARPWR'})
# 5 V outputs (issue 0055 owner round 16): output eFuse, buck, inductor. Looked up 2026-12-08 (jlcsearch).
EFUSE_HI = dict(lib='mega-kvm-power:TPS25970', fp='mega-kvm-power:Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm',
                value='TPS25970ARPWR',
                fields={'LCSC': 'C5219036', 'MPN': 'TI TPS25970ARPWR 2.7-23 V 7 A 9.8 mOhm eFuse, adjustable OVLO, '
                                                   'FLT, auto-retry (same RPW package and pinout as the TPS259470)'})
BUCK5 = dict(lib='mega-kvm-power:TPS56837', fp='mega-kvm-power:Texas_RPA0010A_VQFN-HR-10_3x3mm', value='TPS56837RPAR',
             fields={'LCSC': 'C22428366', 'MPN': 'TI TPS56837RPAR 4.5-28 V 8 A sync buck, D-CAP3, Eco-mode, '
                                                 'VQFN-HR-10 3x3 (no exposed pad); pin-compatible TPS56637 / TPS56A37'})
L_BUCK5 = dict(lib='Device:L', fp='Inductor_SMD:L_Changjiang_FXL1040', value='3.3u',
               fields={'LCSC': 'C2921228', 'MPN': 'BCIHP1040SC-3R3M 3.3 uH, 13.2 mOhm, Irms 11 A, Isat 12 A, 11.6 x 10 mm '
                                                  '(236 in stock 2026-12-09; check the pads against the FXL1040 '
                                                  'land pattern). Alternatives: Changjiang FXL1040-3R3-M C167229, '
                                                  'Sunlord MWSA1004S-3R3MT C408483 (stock not shown)'})
C10U50 = dict(lib='Device:C', fp=FP_C1206, value='10u',
              fields={'LCSC': 'C13585', 'Voltage': '50V', 'MPN': 'Samsung CL31A106KBHNNNE 10 uF 50 V X5R 1206'})
C22U25 = dict(lib='Device:C', fp=FP_C1206, value='22u',
              fields={'LCSC': 'C12891', 'Voltage': '25V', 'MPN': 'Samsung CL31A226KAHNNNE 22 uF 25 V X5R 1206'})
C100P = dict(lib='Device:C', fp=FP_C, value='100p',
             fields={'LCSC': 'C14858', 'Voltage': '50V', 'MPN': '0603 100 pF 50 V C0G (JLC basic)'})
C120P = dict(lib='Device:C', fp=FP_C, value='120p',
             fields={'LCSC': 'C1643', 'Voltage': '50V', 'MPN': '0603CG121J500NT 120 pF 50 V C0G'})
LED_G = dict(lib='Device:LED', fp=FP_LED, value='green', fields={'LCSC': 'C12624', 'MPN': 'KT-0603G 0603 green'})
LED_R = dict(lib='Device:LED', fp=FP_LED, value='red', fields={'LCSC': 'TBD (0603 red, JLC basic)'})
SS34 = dict(lib='Device:D_Schottky', fp='Diode_SMD:D_SMA', value='SS34',
            fields={'LCSC': 'C8678', 'MPN': 'SS34 40 V 3 A SMA'})
B5819W = dict(lib='Device:D_Schottky', fp='Diode_SMD:D_SOD-123', value='B5819W',
              fields={'LCSC': 'C8598', 'MPN': 'B5819W 40 V 1 A SOD-123'})
BAT54WS = dict(lib='Device:D_Schottky', fp='Diode_SMD:D_SOD-323', value='BAT54WS',
               fields={'LCSC': 'C124205', 'MPN': 'Diodes BAT54WS-7-F 30 V 0.2 A Schottky SOD-323'})
LDO = dict(lib='Regulator_Linear:L78L33_SOT89', fp='Package_TO_SOT_SMD:SOT-89-3', value='L78L33ACUTR',
           fields={'LCSC': 'C14170', 'MPN': 'ST L78L33ACUTR (322k in stock 2026-12-09)'})
TVS = dict(lib='mega-kvm-power:TVS_Uni', fp='Diode_SMD:D_SMC', value='SMCJ15A',
           fields={'LCSC': 'C2834490', 'MPN': 'MDD SMCJ15A 1500 W, Vrwm 15 V, Vc 24.4 V'})
PFET = dict(lib='mega-kvm-power:PMOS_TDSON8', fp='Package_SON:Infineon_PG-TDSON-8_6.15x5.15mm',
            value='BSC030P03NS3G', fields={'LCSC': 'C152375', 'MPN': 'Infineon BSC030P03NS3G -30 V 3 mOhm'})
NFET = dict(lib='Transistor_FET:2N7002', fp='Package_TO_SOT_SMD:SOT-23', value='2N7002',
            fields={'LCSC': 'C8545'})
LUG_M4 = dict(lib='Connector_Generic:Conn_01x01', fp='MountingHole:MountingHole_4.3mm_M4_Pad_Via',
              value='M4 lug', fields={'LCSC': 'n/a (ring terminal + M4 screw/nut)', 'Assembly': 'hand'})
HOLE_M3 = dict(lib='Mechanical:MountingHole', fp='MountingHole:MountingHole_3.2mm_M3', value='M3')

# ---- fans, I2C housekeeping and temperature (issue 0052). LCSC numbers, stock
# and prices looked up 2026-11-27 (jlcsearch / LCSC); all leaded, no exposed pad.
FAN_SW = dict(lib='mega-kvm-power:BSP452', fp='Package_TO_SOT_SMD:SOT-223', value='BSP452',
              fields={'LCSC': 'C58074', 'MPN': 'Infineon BSP452 smart high-side switch, 160 mOhm, '
                                                 'current limit 0.7-2.4 A, thermal auto-restart, SOT-223'})
FAN_CTRL = dict(lib='Driver_Motor:EMC2302-x-AIZL', fp='mega-kvm-power:MSOP-10_3x3mm_P0.5mm_Pad0.28',
                value='EMC2302-1-AIZL-TR',
                fields={'LCSC': 'C626969', 'MPN': 'Microchip EMC2302-1-AIZL-TR, 2-ch 26 kHz PWM fan controller, '
                                                  'SMBus 0x2E, MSOP-10 (no pad)'})
I2C_MUX = dict(lib='Interface_Expansion:TCA9548APWR', fp='Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm',
               value='TCA9548APWR', fields={'LCSC': 'C130026', 'MPN': 'TI TCA9548APWR 8-ch I2C switch, TSSOP-24'})
TSENS = dict(lib='Sensor_Temperature:LM75B', fp='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', value='TMP75AIDR',
             fields={'LCSC': 'C30389', 'MPN': 'TI TMP75AIDR (LM75 pinout, 0x48-0x4F), SOIC-8'})
FAN_HDR = dict(lib='Connector_Generic:Conn_01x04', fp='Connector:FanPinHeader_1x04_P2.54mm_Vertical',
               value='FAN', fields={'LCSC': 'C240840', 'MPN': 'Molex 47053-1000 4-pin PWM fan header'})
XH5 = dict(lib='Connector_Generic:Conn_01x05', fp='Connector_JST:JST_XH_B5B-XH-A_1x05_P2.50mm_Vertical',
           value='XH-5', fields={'LCSC': 'C157991', 'MPN': 'JST B5B-XH-A(LF)(SN)'})
