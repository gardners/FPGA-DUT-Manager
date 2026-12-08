"""Reference encoder/decoder for the FPGA-DUT-Manager wire protocol (ADR 0005).

Pure Python, no third-party modules. Used to generate simulation vectors and
to check frames captured from the VHDL testbenches.
"""
import struct
import zlib

MAGIC = 0x4D36
VERSION = 1
T_HEARTBEAT, T_MGMT_SET, T_MGMT_ACK = 0x01, 0x10, 0x11
T_KBD_SET, T_UART_TX, T_UART_SNAP = 0x20, 0x30, 0x31
T_JTAG_REQ, T_JTAG_RESP = 0x40, 0x41
T_RASTER = 0x60
K_PK_LED_MODE, K_PK_LED_HOST = 0x0033, 0x0034  # physical keyboard LEDs (ADR 0005 s4)
K_CON_SCREEN = 0x0035  # console screen: 0 auto, 1 editable, 2 no video, 3 select
K_PK_JTAG = 0x0061  # physical keyboard CPLD JTAG: 0 auto, 1 on, 2 off, 3 on + JTAGEN low (ADR 0014)
PK_JTAG_AUTO, PK_JTAG_ON, PK_JTAG_OFF, PK_JTAG_ON_JTAGEN_LOW = 0, 1, 2, 3
K_OUT_POLICY = 0x0060  # 0 auto (sense), 1 UART/KIO10 on, 2 all off incl. JTAG (issue 0056)
OUTPOL_AUTO, OUTPOL_ON, OUTPOL_OFF = 0, 1, 2
# heartbeat target_flags (byte 40)
TF_KB3V3, TF_VIO, TF_OUT_EN, TF_SENSE_VALID, TF_PWR_HOLD = 0x01, 0x02, 0x04, 0x08, 0x10
K_PWR_CTL = 0x0062  # shield power CTRL0..7 bitmask, bit n = power-board output n (issue 0049)
K_KJ_QUIET = 0x0063  # kbd JTAG quiet: 0 off, 1 (default) pause the kbd host during kbd JTAG, 2 kbd host stopped (issue 0054)
KJ_QUIET_OFF, KJ_QUIET_PAUSE, KJ_QUIET_STOP = 0, 1, 2
K_TDO_VOTE = 0x0064  # JTAG TDO sampling: 0 single, 1 majority of 3 (half >= 4), 2 of 5 (half >= 6) (issue 0054)
TDO_VOTE_SINGLE, TDO_VOTE_3, TDO_VOTE_5 = 0, 1, 2
K_VLAN = 0x0043  # inter-board VLAN ID u16 (0..4094, default 1650; 0 = untagged), issue 0060
K_HDMI_OWNER = 0x0044  # HDMI IN owner: 0 follows the video target (default), 1 DUT0, 2 DUT1, 3 none
K_RELAY_VIEW = 0x0045  # relayed full view: 0 complete pictures (triple buffered), 1 live line by line (default)
RELAY_VIEW_COMPLETE, RELAY_VIEW_LIVE = 0, 1
HDMI_OWNER_FOLLOW, HDMI_OWNER_DUT0, HDMI_OWNER_DUT1, HDMI_OWNER_NONE = 0, 1, 2, 3
VLAN_DEFAULT = 1650
K_HOST_VLAN = 0x0046  # host VLAN ID u16 (0..4094, default 0 = untagged), issue 0062
HOST_VLAN_DEFAULT = 0
# VLAN subnet base IPv4 (/24, last octet must be 0; default 10.231.50.0), issue 0063.
# The board's VLAN identity = base + 16 + DIP[7:4] on the key 0x0043 VLAN.
K_KVM = 0x0048      # cross-board KVM: 1 on (default), 0 off (issue 0044, ADR 0015)
K_KBD_TARGET, K_VID_TARGET = 0x0030, 0x0031
TGT_MACHINE = 0x80  # keys 0x0030/0x0031: 0x80 + machine number (any board)
SEL_REMOTE = 0xE    # heartbeat byte 43 nibble: a machine on another board
CAP_KVM = 1 << 9
K_VLAN_BASE = 0x0047
VLAN_BASE_DEFAULT = bytes([10, 231, 50, 0])


def vlan_ident(base, board, vid=VLAN_DEFAULT):
    """VLAN identity of board B (DIP[7:4]): base + 16 + B; 0.0.0.0 when the
    inter-board VLAN (key 0x0043) is 0 (issue 0063)."""
    return bytes(4) if not vid else bytes(base[:3]) + bytes([16 + (board & 15)])
# JTAG_REQ flags (offset 18): b0 abort/reset session, b1 target = physical
# keyboard CPLD (ADR 0014); JTAG_RESP byte 17 = target (0 DUT, 1 keyboard)
JF_ABORT, JF_KBD = 0x0001, 0x0002
JT_DUT, JT_KBD = 0, 1
# heartbeat capabilities (byte 32)
CAP_UART, CAP_JTAG, CAP_KBD_DEV, CAP_PHYS_KBD, CAP_HDMI, CAP_THUMBS, CAP_KBD_JTAG = \
    0x01, 0x02, 0x04, 0x08, 0x10, 0x80, 0x100
# heartbeat byte 76 kbd_phys_type
PHYS_TYPES = {0: "none", 1: "MK-I", 2: "MK-II", 3: "type3"}
# heartbeat byte 109, what HDMI OUT shows (issues 0029, 0032)
CON_SHOWN = {0: "editable", 1: "no-video", 2: "select", 3: "passthrough", 4: "relayed"}
CON_PASSTHROUGH = 3
CON_RELAYED = 4   # full-resolution relayed picture of the video target (issue 0060)
CON_REMOTE = 5    # a remote machine's live stream (issue 0044)
CON_SHOWN[CON_REMOTE] = "remote"
# heartbeat byte 108 video_flags (ADR 0005 s8; b3/b4 issue 0040)
VF_CLOCK, VF_LOCKED, VF_CAPTURE, VF_HDMI, VF_ISLANDS = 0x01, 0x02, 0x04, 0x08, 0x10
PORT_MGMT, PORT_HB, PORT_KBD, PORT_UART, PORT_JTAG = 6500, 6501, 6502, 6503, 6507
PORT_RASTER = 6504
# raster flags (ADR 0005 section 8)
RF_VSYNC, RF_VPOL, RF_HPOL, RF_ACTIVE, RF_FIRST, RF_DROPPED, RF_LOCKED = 1, 2, 4, 8, 16, 32, 64
ENC_RAW, ENC_RLE24 = 0, 1


def mac(s):
    return bytes(int(x, 16) for x in s.split(":"))


def ip(s):
    return bytes(int(x) for x in s.split("."))


def ip_csum(hdr):
    s = 0
    for i in range(0, len(hdr), 2):
        s += (hdr[i] << 8) | hdr[i + 1]
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return (~s) & 0xFFFF


def with_fcs(frame):
    if len(frame) < 60:
        frame = frame + bytes(60 - len(frame))
    return frame + struct.pack("<I", zlib.crc32(frame) & 0xFFFFFFFF)


def eth(dst, src, etype, payload):
    return dst + src + struct.pack(">H", etype) + payload


def ipv4(src, dst, proto, payload, ident=0):
    hdr = bytearray(struct.pack(">BBHHHBBH4s4s", 0x45, 0, 20 + len(payload), ident,
                                0x4000, 64, proto, 0, src, dst))
    struct.pack_into(">H", hdr, 10, ip_csum(hdr))
    return bytes(hdr) + payload


def udp(sport, dport, payload):
    return struct.pack(">HHHH", sport, dport, 8 + len(payload), 0) + payload


def arp_request(sha, spa, tpa):
    return struct.pack(">HHBBH6s4s6s4s", 1, 0x0800, 6, 4, 1, sha, spa, bytes(6), tpa)


def icmp_echo(ident, seq, data):
    body = bytearray(struct.pack(">BBHHH", 8, 0, 0, ident, seq) + data)
    struct.pack_into(">H", body, 2, ip_csum(body + (b"\0" if len(body) % 2 else b"")))
    return bytes(body)


def custom(ptype, dut, payload, flags=0):
    return struct.pack(">HBBHBB", MAGIC, VERSION, ptype, len(payload), dut, flags) + payload


def mgmt_set(dut, cmd_id, key, value):
    return custom(T_MGMT_SET, dut, struct.pack(">HHH", cmd_id, key, len(value)) + value)


def kbd_set(dut, pressed_keys):
    bits = 0
    for k in pressed_keys:
        bits |= 1 << k
    return custom(T_KBD_SET, dut, bits.to_bytes(10, "little"))


def uart_tx(dut, offset, cmd_id, data, clear=False):
    return custom(T_UART_TX, dut,
                  struct.pack(">IHBBH", offset, cmd_id, 1 if clear else 0, 0, len(data)) + data)


def bits_to_bytes(bits):
    """bits: string of '0'/'1', first character = first bit shifted."""
    out = bytearray((len(bits) + 7) // 8)
    for i, c in enumerate(bits):
        if c == "1":
            out[i // 8] |= 1 << (i % 8)
    return bytes(out)


HDR_LEN = 8
JTAG_REQ_FIXED = 16
# largest JTAG_REQ: an RX slot holds 2047 bytes incl. FCS, so the UDP payload
# is <= 2001 = 8 + 16 + 2 * 988 (issue 0059); larger -> status 3 (bad format)
JTAG_MAX_BITS = 7904
IP_UDP_OVERHEAD = 28
MTU_MIN = 576


def jtag_max_bits_for_mtu(mtu):
    """Largest JTAG_REQ bit count in one unfragmented IPv4 packet (mirrors
    dp_jtag_max_bits_for_mtu): 1500 -> 5792, >= 2028 -> JTAG_MAX_BITS."""
    if mtu < MTU_MIN:
        return 0
    return min(JTAG_MAX_BITS, 8 * ((mtu - IP_UDP_OVERHEAD - HDR_LEN - JTAG_REQ_FIXED) // 2))


def jtag_req(dut, seq, tms, tdi, half=2, report_us=0, flags=0):
    assert len(tms) == len(tdi)
    return custom(T_JTAG_REQ, dut,
                  struct.pack(">IIHHI", seq, half, report_us, flags, len(tms)) +
                  bits_to_bytes(tms) + bits_to_bytes(tdi))


# ----------------------------------------------------------------- decoding
def parse_frame(f):
    """Return a dict describing an Ethernet frame (FCS stripped and checked)."""
    body, fcs = f[:-4], f[-4:]
    d = {"fcs_ok": struct.pack("<I", zlib.crc32(body) & 0xFFFFFFFF) == fcs,
         "dst": body[0:6], "src": body[6:12], "etype": struct.unpack(">H", body[12:14])[0]}
    if d["etype"] == 0x0806:
        (_, _, _, _, oper, sha, spa, tha, tpa) = struct.unpack(">HHBBH6s4s6s4s", body[14:42])
        d.update(kind="arp", oper=oper, sha=sha, spa=spa, tha=tha, tpa=tpa)
    elif d["etype"] == 0x0800:
        iph = body[14:34]
        total = struct.unpack(">H", iph[2:4])[0]
        d.update(ip_ok=ip_csum(iph) == 0, proto=iph[9], ip_src=iph[12:16], ip_dst=iph[16:20])
        l4 = body[34:14 + total]
        if iph[9] == 1:
            d.update(kind="icmp", icmp=l4, icmp_ok=ip_csum(l4 + (b"\0" if len(l4) % 2 else b"")) == 0)
        elif iph[9] == 17:
            sport, dport, ulen, _ = struct.unpack(">HHHH", l4[:8])
            p = l4[8:ulen]
            d.update(kind="udp", sport=sport, dport=dport, payload=p)
            if len(p) >= 8:
                magic, ver, ptype, plen, dut, flags = struct.unpack(">HBBHBB", p[:8])
                d.update(magic=magic, ver=ver, ptype=ptype, plen=plen, dut=dut, body=p[8:])
    return d


def decode_heartbeat(b):
    f = {}
    (f["hb_seq"], f["boot_id"], f["build_id"], f["dna"], f["topo_index"], f["topo_count"],
     f["dip"], f["link_flags"], f["caps"], f["cfg_gen"], f["target_flags"], f["kbd_owner"],
     f["kbd_policy"], f["selected"]) = struct.unpack(">IIIQBBBBIIBBBB", b[:36])
    f["kbd_eff"] = int.from_bytes(b[36:46], "little")
    f["kbd_udp"] = int.from_bytes(b[46:56], "little")
    f["kbd_phys"] = int.from_bytes(b[56:66], "little")
    (f["phys_change"], f["phys_type"], f["jtag_status"], f["jtag_next_seq"], f["uart_rx_seq"],
     f["uart_tx_acc"], f["rx_rejects"], f["tx_drops"]) = struct.unpack(">HBBIIIHH", b[66:86])
    f["dut_leds"] = b[86:98]
    f["addr_src"], f["dut_id"] = b[98], b[99]
    if len(b) >= 124:  # video block (ADR 0005 section 8), bytes 108..131 of the datagram
        (f["video_flags"], f["console_screen"], f["h_total"], f["v_total"], f["h_active"], f["v_active"],
         f["pixel_clock_hz"], f["frames_captured"], f["raster_lines_dropped"],
         f["tmds_decode_errors"], _) = struct.unpack(">BBHHHHIIHHH", b[100:124])
    if len(b) >= 132:  # link block (ADR 0005 section 3a), bytes 132..139 of the datagram
        (f["rx_phase_pos"], f["rx_eye_width"], f["rx_hunts"], f["rx_bad_frames"],
         f["rx_link_flags"], f["rx_reneg"]) = struct.unpack(">BBHHBB", b[124:132])
        f["link_speed"] = (f["rx_link_flags"] >> 2) & 3   # issue 0070
    if len(b) >= 144:  # memory block (ADR 0005 section 3b), bytes 140..151 of the datagram
        (f["mem_flags"], f["vio_dips"], f["mem_errors"], f["mem_dq_fail"], f["mem_test_kib"],
         f["mem_first_err"]) = struct.unpack(">BBHHHI", b[132:144])   # vio_dips: byte 141, issue 0071
    if len(b) >= 152:  # shield block (ADR 0005 section 3c), bytes 152..159 of the datagram
        (f["shd_flags"], f["shd_revision"], f["shd_features"], f["shd_sense"], f["shd_hdmi"],
         f["shd_pwr"], f["shd_i2c_errors"]) = struct.unpack(">BBBBBBH", b[144:152])
    if len(b) >= 180:  # relay block (ADR 0005 section 3d), bytes 160..187 of the datagram
        vals = struct.unpack(">12HBBBB", b[152:180])
        f.update(zip(RELAY_FIELDS, vals))
    if len(b) >= 188:  # relay receive load (ADR 0005 section 3d), bytes 188..195 of the datagram
        f.update(zip(RXLOAD_FIELDS, struct.unpack(">HHHBB", b[180:188])))
    if len(b) >= 192:  # network block (ADR 0005 section 3e), bytes 196..199 of the datagram
        f.update(zip(NET_FIELDS, struct.unpack(">HH", b[188:192])))
    if len(b) >= 200:  # VLAN identity (ADR 0005 section 3e), bytes 200..207 of the datagram
        f.update(zip(VIDENT_FIELDS, struct.unpack(">4sHH", b[192:200])))
    if len(b) >= 228:  # neighbour block (ADR 0005 section 3f), bytes 208..235 of the datagram
        f.update(zip(NB_FIELDS, struct.unpack(NB_HB_FMT, b[200:228])))
    if len(b) >= 256:  # KVM block (ADR 0005 section 3g), bytes 236..263 of the datagram
        f.update(zip(KVM_FIELDS, struct.unpack(KVM_HB_FMT, b[228:256])))
    return f


SHD_FIELDS = ("shd_flags", "shd_revision", "shd_features", "shd_sense", "shd_hdmi", "shd_pwr",
              "shd_i2c_errors")
# shd_flags bits (ADR 0005 section 3c, issue 0049)
SF_BUILD, SF_PROBED, SF_PRESENT, SF_SENSE, SF_PWRB, SF_ADOPTED = 0x01, 0x02, 0x04, 0x08, 0x10, 0x20


# relay block (ADR 0005 section 3d, issue 0061): 12 wrapping u16 counters,
# then relay_flags, last machine (0xFF none), last scale, full picture age
RELAY_FIELDS = ("rl_req_sent", "rl_req_full", "rl_rx_req", "rl_rx_lines", "rl_rx_bad", "rl_rx_ovf",
                "rl_rx_nosrc", "rl_rx_vlan", "rl_rx_long", "rl_rx_foreign", "rl_full_pics",
                "rl_full_swaps", "rl_flags", "rl_last_machine", "rl_last_scale", "rl_full_age")
# relay_flags bits (heartbeat byte 184); b6 = key 0x0045 is 1 (live view)
RLF_FULL_WANT, RLF_FULL_FRESH, RLF_FULL_STALE, RLF_LAST_VALID, RLF_LAST_NOSRC, RLF_STREAMING = \
    0x01, 0x02, 0x04, 0x08, 0x10, 0x20
RLF_LIVE = 0x40
# relay receive load (ADR 0005 section 3d, bytes 188..195; issue 0060 relay-rx-speed):
# receive FIFO peak fill in the last second (entries), writer stalls and memory
# waits (wrapping, 2.048 us units), word FIFO peak / 2, log2 receive FIFO entries
RXLOAD_FIELDS = ("rl_fifo_hwm", "rl_wr_stall", "rl_mem_wait", "rl_wf_hwm", "rl_fifo_aw")
# network block (ADR 0005 section 3e, bytes 196..199; issue 0062): host VLAN
# (key 0x0046, 0 = untagged) and frames dropped for their VLAN (wrapping)
NET_FIELDS = ("host_vlan", "host_vlan_drops")
# VLAN identity (bytes 200..207, issue 0063): vlan_ip (4 bytes, 0.0.0.0 = off),
# vlan = key 0x0043, vlan_hits = ARP/ICMP requests answered for vlan_ip (wrapping)
VIDENT_FIELDS = ("vlan_ip", "vlan", "vlan_hits")
# neighbour block (bytes 208..235, issue 0069; ADR 0007 point 2): link state,
# the peer's last HELLO and the link counters (u16, wrapping)
NB_FIELDS = ("nb_flags", "nb_role", "nb_peer_dip", "nb_peer_role", "nb_peer_dna", "nb_peer_build",
             "nb_rx_frames", "nb_crc_errs", "nb_uart_errs", "nb_fmt_errs", "nb_tx_frames", "nb_peer_seq")
NB_HB_FMT = ">BBBBQI6H"
# nb_flags bits (heartbeat byte 208)
NBF_BUILD, NBF_PRESENT, NBF_CLASH, NBF_LOOPBACK, NBF_HEARD_US, NBF_VALID, NBF_MISMATCH = \
    0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40
NB_ROLES = {0: "standalone", 1: "primary", 2: "secondary"}
# KVM block (bytes 236..263, issue 0044, ADR 0015): selection, known remote
# machines, epoch, keyboard/stream counters (u16, wrapping), lock phase/trim
KVM_FIELDS = ("kvm_flags", "kvm_kbd_machine", "kvm_vid_machine", "kvm_remote", "kvm_known", "kvm_epoch",
              "kvm_tx_ctrl", "kvm_rx_ctrl", "kvm_rx_stale", "kvm_kbd_timeouts", "kvm_lines", "kvm_missing",
              "kvm_late", "kvm_resyncs", "kvm_phase", "kvm_trim")
KVM_HB_FMT = ">BBBBI9Hbb"
# kvm_flags bits (heartbeat byte 236)
KVF_BUILD, KVF_ENABLED, KVF_KBD_REMOTE, KVF_VID_REMOTE, KVF_KBD_REACH, KVF_VID_REACH, KVF_LOCKED, \
    KVF_STREAMING = 0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80
# kvm_remote bits (heartbeat byte 239)
KVR_DUT0, KVR_DUT1, KVR_STREAM_DUT1, KVR_STATUS, KVR_POWERED, KVR_CLASH = 0x01, 0x02, 0x04, 0x08, 0x10, 0x20
NB_STANDALONE, NB_PRIMARY, NB_SECONDARY = 0, 1, 2


# ------------------------------------------- neighbour link (ADR 0007, issue 0069)
# UART 8N1 at 1 Mbaud between the two supervisors of a unit. Frame:
#   A5 5A type len(u16 BE) payload crc(u16 BE)
# CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF, no reflection, no final xor)
# over type, len and payload. Types: 0x01 HELLO; others reserved (phase 2).
NB_SYNC = b"\xa5\x5a"
NB_T_HELLO = 0x01
NB_LEN_MAX = 1600
NB_HELLO_MAGIC = 0x4E42   # "NB"
NB_HELLO_VERSION = 1
NB_HELLO_FMT = ">HBBBBQIII2x"   # 28 bytes
# HELLO flags (payload byte 5): b0 the sender hears a peer, b1 B clash, b2 loopback
NBH_PRESENT, NBH_CLASH, NBH_LOOPBACK = 0x01, 0x02, 0x04


def crc16_ccitt(data, crc=0xFFFF):
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def nb_frame(ftype, payload):
    body = bytes([ftype]) + struct.pack(">H", len(payload)) + payload
    return NB_SYNC + body + struct.pack(">H", crc16_ccitt(body))


def nb_hello(dip, role, flags, dna, build_id, boot_id, seq):
    return nb_frame(NB_T_HELLO, struct.pack(NB_HELLO_FMT, NB_HELLO_MAGIC, NB_HELLO_VERSION, dip, role,
                                            flags, dna, build_id, boot_id, seq))


def nb_decode(frame):
    """One complete neighbour-link frame -> dict (type, len, crc_ok, payload;
    HELLO fields for type 1). Raises ValueError on bad sync/length."""
    if frame[:2] != NB_SYNC or len(frame) < 7:
        raise ValueError("no sync")
    ftype, n = frame[2], struct.unpack(">H", frame[3:5])[0]
    if len(frame) != 7 + n:
        raise ValueError("length %d != %d" % (len(frame), 7 + n))
    d = {"type": ftype, "len": n, "payload": frame[5:5 + n],
         "crc_ok": crc16_ccitt(frame[2:5 + n]) == struct.unpack(">H", frame[5 + n:])[0]}
    if ftype == NB_T_HELLO and n >= 26:
        (d["magic"], d["version"], d["dip"], d["role"], d["flags"], d["dna"], d["build_id"],
         d["boot_id"], d["seq"]) = struct.unpack(">HBBBBQIII", frame[5:31])
    return d


MEM_FIELDS = ("mem_flags", "mem_errors", "mem_dq_fail", "mem_test_kib", "mem_first_err")
# mem_flags bits: b0 DDR3 calibrated, b1 self-test running, b2 self-test done,
# b3 self-test passed (valid when done)
MEM_CALIBRATED, MEM_ST_RUNNING, MEM_ST_DONE, MEM_ST_PASS = 1, 2, 4, 8

LINK_FIELDS = ("rx_phase_pos", "rx_eye_width", "rx_hunts", "rx_bad_frames", "rx_link_flags", "rx_reneg")
# rx_link_flags (byte 138): b0 hunting, b1 RX MMCM locked, b3:2 link speed
# (issue 0070: LINK_SPEED_*), b4 PHY held in reset for renegotiation;
# rx_reneg (byte 139): gigabit renegotiation attempts since configuration
# (saturates at 255)
RXF_HUNTING, RXF_LOCKED, RXF_PHY_HOLD = 1, 2, 16
LINK_SPEED_NONE, LINK_SPEED_10, LINK_SPEED_100, LINK_SPEED_1000 = 0, 1, 2, 3
LINK_SPEED_NAMES = ("none", "10", "100", "1000")

VIDEO_FIELDS = ("video_flags", "h_total", "v_total", "h_active", "v_active", "pixel_clock_hz",
                "frames_captured", "raster_lines_dropped", "tmds_decode_errors")


def rle24_encode(pixels):
    """Raw RGB888 bytes -> RLE24 (count u8 1..255, R, G, B) tuples."""
    assert len(pixels) % 3 == 0
    out = bytearray()
    i, n = 0, len(pixels)
    while i < n:
        px = pixels[i:i + 3]
        c = 1
        while c < 255 and i + 3 * c < n and pixels[i + 3 * c:i + 3 * c + 3] == px:
            c += 1
        out += bytes([c]) + px
        i += 3 * c
    return bytes(out)


def rle24_decode(data):
    if len(data) % 4:
        raise ValueError("RLE24 length not a multiple of 4")
    out = bytearray()
    for i in range(0, len(data), 4):
        if data[i] == 0:
            raise ValueError("RLE24 count 0")
        out += data[i + 1:i + 4] * data[i]
    return bytes(out)


RASTER_VERSION = 1
RASTER_HDR = ">BBBxIHHHHHHHHI16s"  # 44 bytes after the common header (ADR 0005 s8)
RASTER_MAX_PX = 1024


def encode_raster(dut, frame, line, h_total, v_total, pixels, hs_start=0, hs_end=0, flags=0,
                  uart_rx_seq=0, uart_hist=b"", rle=False, v_active=0):
    """pixels: raw RGB888 bytes (empty for blanking lines). rle=True uses RLE24 only when
    strictly smaller than raw (ADR rule)."""
    assert len(pixels) % 3 == 0 and len(uart_hist) <= 16
    active = len(pixels) // 3
    enc, payload = ENC_RAW, pixels
    if rle and pixels:
        r = rle24_encode(pixels)
        if len(r) < len(pixels):
            enc, payload = ENC_RLE24, r
    hist = bytes(16 - len(uart_hist)) + uart_hist
    b = struct.pack(RASTER_HDR, RASTER_VERSION, enc, flags, frame, line, h_total, v_total,
                    active, v_active, hs_start, hs_end, len(payload), uart_rx_seq, hist)
    return custom(T_RASTER, dut, b + payload)


def decode_raster(b):
    """b: datagram body after the 8-byte common header. Returns dict incl. 'pixels'
    (always raw RGB888, RLE24 expanded)."""
    f = {}
    (f["version"], f["encoding"], f["flags"], f["frame"], f["line"], f["h_total"], f["v_total"],
     f["active_count"], f["v_active"], f["hs_start"], f["hs_end"], f["payload_bytes"],
     f["uart_rx_seq"], f["uart_rx_history"]) = struct.unpack(RASTER_HDR, b[:44])
    if f["version"] != RASTER_VERSION:
        raise ValueError("unknown raster format version %d" % f["version"])
    if f["active_count"] > RASTER_MAX_PX:
        raise ValueError("raster line wider than %d px" % RASTER_MAX_PX)
    data = b[44:44 + f["payload_bytes"]]
    if len(data) != f["payload_bytes"]:
        raise ValueError("raster payload truncated")
    f["pixels"] = rle24_decode(data) if f["encoding"] == ENC_RLE24 else data
    if len(f["pixels"]) != 3 * f["active_count"]:
        raise ValueError("raster pixel count != active_count")
    return f


def decode_snapshot(b):
    f = {}
    (f["boot_id"], f["snap_seq"], f["rx_seq"], f["tx_accepted"], f["tx_emitted"], f["tx_free"],
     f["framing_errors"], f["rx_overflows"], f["tx_rejects"], f["clear_gen"], f["rx_seq_at_clear"],
     f["baud_nco"], _) = struct.unpack(">IIIIIHHHHHIIH", b[:40])
    f["rx_history"] = b[40:552]
    f["tx_history"] = b[552:680]
    return f


def decode_jtag_resp(b):
    seq, nxt, status, target, nbytes, bits = struct.unpack(">IIBBHI", b[:16])
    return {"seq": seq, "next_seq": nxt, "status": status, "target": target, "tdo_bytes": nbytes,
            "bit_count": bits, "tdo": b[16:16 + nbytes]}


def decode_ack(b):
    cmd, key, status, _, gen = struct.unpack(">HHBBI", b[:10])
    return {"cmd_id": cmd, "key": key, "status": status, "cfg_gen": gen}


# ------------------------------------------------- FPGA -> host encoders (tests)
def encode_heartbeat(dut, f):
    b = struct.pack(">IIIQBBBBIIBBBB", f["hb_seq"], f["boot_id"], f["build_id"], f["dna"],
                    f["topo_index"], f["topo_count"], f["dip"], f["link_flags"], f["caps"],
                    f["cfg_gen"], f["target_flags"], f["kbd_owner"], f["kbd_policy"], f["selected"])
    b += f["kbd_eff"].to_bytes(10, "little") + f["kbd_udp"].to_bytes(10, "little") + \
        f["kbd_phys"].to_bytes(10, "little")
    b += struct.pack(">HBBIIIHH", f["phys_change"], f["phys_type"], f["jtag_status"],
                     f["jtag_next_seq"], f["uart_rx_seq"], f["uart_tx_acc"], f["rx_rejects"],
                     f["tx_drops"])
    b += f["dut_leds"] + bytes([f.get("addr_src", 0), f.get("dut_id", 0)])
    assert len(b) == 100
    if "video_flags" in f:  # optional video block -> 124-byte payload
        b += struct.pack(">BBHHHHIIHHH", f["video_flags"], f.get("console_screen", 0), f["h_total"], f["v_total"],
                         f["h_active"], f["v_active"], f["pixel_clock_hz"], f["frames_captured"],
                         f["raster_lines_dropped"], f["tmds_decode_errors"], 0)
    if "rx_phase_pos" in f:  # link block (needs the video block) -> 132-byte payload
        assert len(b) == 124
        b += struct.pack(">BBHHBB", f["rx_phase_pos"], f["rx_eye_width"], f["rx_hunts"],
                         f["rx_bad_frames"], f["rx_link_flags"], f.get("rx_reneg", 0))
    if "mem_flags" in f:  # memory block (needs the link block) -> 144-byte payload
        assert len(b) == 132
        b += struct.pack(">BBHHHI", f["mem_flags"], f.get("vio_dips", 0), f["mem_errors"], f["mem_dq_fail"],
                         f["mem_test_kib"], f["mem_first_err"])
    if "shd_flags" in f:  # shield block (needs the memory block) -> 152-byte payload
        assert len(b) == 144
        b += struct.pack(">BBBBBBH", f["shd_flags"], f["shd_revision"], f["shd_features"],
                         f["shd_sense"], f["shd_hdmi"], f["shd_pwr"], f["shd_i2c_errors"])
    if "rl_req_sent" in f:  # relay block (needs the shield block) -> 180-byte payload
        assert len(b) == 152
        b += struct.pack(">12HBBBB", *(f[k] for k in RELAY_FIELDS))
    if "rl_fifo_hwm" in f:  # relay receive load (needs the relay block) -> 188-byte payload
        assert len(b) == 180
        b += struct.pack(">HHHBB", *(f[k] for k in RXLOAD_FIELDS))
    if "host_vlan" in f:  # network block (needs the receive load) -> 192-byte payload
        assert len(b) == 188
        b += struct.pack(">HH", *(f[k] for k in NET_FIELDS))
    if "vlan_ip" in f:  # VLAN identity (needs the host VLAN fields) -> 200-byte payload
        assert len(b) == 192
        b += struct.pack(">4sHH", *(f[k] for k in VIDENT_FIELDS))
    if "nb_flags" in f:  # neighbour block (needs the VLAN identity) -> 228-byte payload
        assert len(b) == 200
        b += struct.pack(NB_HB_FMT, *(f[k] for k in NB_FIELDS))
    if "kvm_flags" in f:  # KVM block (needs the neighbour block) -> 256-byte payload
        assert len(b) == 228
        b += struct.pack(KVM_HB_FMT, *(f[k] for k in KVM_FIELDS))
    return custom(T_HEARTBEAT, dut, b)


def encode_snapshot(dut, f):
    b = struct.pack(">IIIIIHHHHHIIH", f["boot_id"], f["snap_seq"], f["rx_seq"], f["tx_accepted"],
                    f["tx_emitted"], f["tx_free"], f["framing_errors"], f["rx_overflows"],
                    f["tx_rejects"], f["clear_gen"], f["rx_seq_at_clear"], f["baud_nco"], 0)
    b += f["rx_history"] + f["tx_history"]
    assert len(b) == 680
    return custom(T_UART_SNAP, dut, b)


def encode_jtag_resp(dut, seq, nxt, status, bits, tdo, target=JT_DUT):
    return custom(T_JTAG_RESP, dut, struct.pack(">IIBBHI", seq, nxt, status, target, len(tdo), bits) + tdo)


def encode_ack(dut, cmd, key, status, gen):
    return custom(T_MGMT_ACK, dut, struct.pack(">HHBBI", cmd, key, status, 0, gen))


# ------------------------------------------------------------------ DHCP
def dhcp_reply(msg_type, xid, yiaddr, chaddr, server, lease=3600):
    """BOOTREPLY with options 53, 54, 51, 1 (UDP payload)."""
    b = bytearray(236)
    b[0], b[1], b[2] = 2, 1, 6
    struct.pack_into(">I", b, 4, xid)
    b[16:20] = yiaddr
    b[28:34] = chaddr
    opts = bytes([53, 1, msg_type, 54, 4]) + server + bytes([51, 4]) + struct.pack(">I", lease) + \
        bytes([1, 4, 255, 255, 255, 0, 255])
    return bytes(b) + b"\x63\x82\x53\x63" + opts


def parse_dhcp(p):
    """Decode a client DHCP message (UDP payload) -> dict with options."""
    d = {"op": p[0], "xid": struct.unpack(">I", p[4:8])[0], "flags": struct.unpack(">H", p[10:12])[0],
         "ciaddr": p[12:16], "chaddr": p[28:34], "cookie": p[236:240], "opts": {}, "len": len(p)}
    i = 240
    while i < len(p) and p[i] != 255:
        if p[i] == 0:
            i += 1
            continue
        d["opts"][p[i]] = p[i + 2:i + 2 + p[i + 1]]
        i += 2 + p[i + 1]
    return d


# ------------------------------------------- thumbnail relay (ADR 0005 s10)
# Raw Ethernet, EtherType 0x88B5 (IEEE local experimental), issue 0038.
ETH_THUMB = 0x88B5
TH_VERSION = 1
TH_SUB_REQ, TH_SUB_LINES, TH_SUB_NOSRC = 1, 2, 3
TH_SCALE_HALF, TH_SCALE_QUARTER = 1, 2      # 320x200 / 160x100 tiles
TH_SCALE_FULL = 3                           # 1/1: the whole active picture (issue 0060)
# request byte 6 flags (issue 0060, hardweb hwvs_implementation.md s7)
TH_RF_TARGETED, TH_RF_PRIORITY = 0x01, 0x02
TH_ENC_RAW, TH_ENC_RLE24 = 0, 1             # RAW888 / RLE24 (as raster)
TH_FLAG_PRESENT, TH_FLAG_LAST = 1, 2
TH_HDR = ">BBHBBBBIHHHHH"                   # 22 bytes after the Ethernet header
TH_REQ = ">BBHBBBB"                         # 8 bytes: ..., scale, div, flags, target
TH_PKT_BUDGET = 8000                        # payload bytes per frame (FPGA packing)
BCAST_MAC = b"\xff" * 6


def thumb_tile_size(scale):
    return (320, 200) if scale == TH_SCALE_HALF else (160, 100)


def thumb_request_body(scale=TH_SCALE_HALF, div=2, flags=0, target=0):
    """Request body (8 bytes). flags: TH_RF_TARGETED (target = machine
    number in byte 7), TH_RF_PRIORITY."""
    return struct.pack(TH_REQ, TH_VERSION, TH_SUB_REQ, MAGIC, scale, div, flags, target)


def vlan_tag(frame, vid):
    """Insert an 802.1Q tag (TPID 0x8100, PCP 0, DEI 0, VID) after the source
    MAC of an untagged frame (no FCS). vid 0 = leave untagged."""
    if not vid:
        return frame
    return frame[:12] + struct.pack(">HH", 0x8100, vid & 0x0FFF) + frame[12:]


def vlan_untag(frame):
    """(vid, untagged frame): vid None when the frame carries no 802.1Q tag."""
    if len(frame) >= 18 and frame[12:14] == b"\x81\x00":
        return struct.unpack(">H", frame[14:16])[0] & 0x0FFF, frame[:12] + frame[16:]
    return None, frame


def parse_frame_vlan(f):
    """parse_frame for a frame that may carry an 802.1Q tag (FCS included):
    the result has "vid" (0 = untagged) and "wire_len" (incl. tag and FCS);
    all other fields are those of the untagged frame (issue 0062)."""
    vid, u = vlan_untag(f[:-4])
    d = parse_frame(u + struct.pack("<I", zlib.crc32(u) & 0xFFFFFFFF))
    d["fcs_ok"] = struct.pack("<I", zlib.crc32(f[:-4]) & 0xFFFFFFFF) == f[-4:]
    d["vid"] = vid or 0
    d["wire_len"] = len(f)
    return d


def thumb_request(src, scale=TH_SCALE_HALF, div=2, flags=0, target=0, vlan=0):
    """Broadcast request frame (no FCS), tagged with vlan unless 0."""
    return vlan_tag(eth(BCAST_MAC, src, ETH_THUMB, thumb_request_body(scale, div, flags, target)), vlan)


def thumb_line_bytes(line, enc):
    """One tile line (RGB888 bytes) in the given encoding."""
    return line if enc == TH_ENC_RAW else rle24_encode(line)


def thumb_frame(dst, src, machine, frame, row, lines, scale, height, enc=None, flags=TH_FLAG_PRESENT,
                vlan=0):
    """Lines frame (no FCS). lines: list of RGB888 byte strings (one tile row
    each). enc None = RLE24 when the RLE24 bytes of all lines are fewer.
    Scale 3 (1/1): the width is the line length (the active width)."""
    width = len(lines[0]) // 3 if scale == TH_SCALE_FULL else thumb_tile_size(scale)[0]
    assert all(len(x) == 3 * width for x in lines)
    if enc is None:
        enc = TH_ENC_RLE24 if sum(len(rle24_encode(x)) for x in lines) < sum(len(x) for x in lines) \
            else TH_ENC_RAW
    pl = b"".join(thumb_line_bytes(x, enc) for x in lines)
    hdr = struct.pack(TH_HDR, TH_VERSION, TH_SUB_LINES, MAGIC, machine, flags, scale, enc, frame,
                      row, len(lines), width, height, len(pl))
    return vlan_tag(eth(dst, src, ETH_THUMB, hdr + pl), vlan)


def thumb_nosrc(dst, src, machine, vlan=0):
    hdr = struct.pack(TH_HDR, TH_VERSION, TH_SUB_NOSRC, MAGIC, machine, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    return vlan_tag(eth(dst, src, ETH_THUMB, hdr), vlan)


def thumb_packets(dst, src, machine, frame, tile, scale, budget=TH_PKT_BUDGET, vlan=0):
    """The FPGA's packing (thumb_tx): per line RLE24 when strictly smaller
    than RAW888; lines are packed while the encoding stays the same and the
    payload stays within budget. tile: list of RGB888 rows. Flag b1 marks the
    picture's last frame."""
    out, cur, cur_enc, size = [], [], None, 0
    first = 0
    for i, line in enumerate(tile):
        r = rle24_encode(line)
        enc, n = (TH_ENC_RLE24, len(r)) if len(r) < len(line) else (TH_ENC_RAW, len(line))
        if cur and (enc != cur_enc or size + n > budget):
            out.append((first, cur, cur_enc))
            cur, size = [], 0
        if not cur:
            first, cur_enc = i, enc
        cur.append(line)
        size += n
    if cur:
        out.append((first, cur, cur_enc))
    return [thumb_frame(dst, src, machine, frame, f, ls, scale, len(tile), enc=e,
                        flags=TH_FLAG_PRESENT | (TH_FLAG_LAST if k == len(out) - 1 else 0), vlan=vlan)
            for k, (f, ls, e) in enumerate(out)]


def decode_thumb(body):
    """body: Ethernet payload (after the 14-byte header). Returns a dict; for
    lines frames 'lines' holds the decoded RGB888 rows."""
    if len(body) < 8:
        raise ValueError("thumbnail frame too short")
    ver, sub, magic = body[0], body[1], struct.unpack(">H", body[2:4])[0]
    if ver != TH_VERSION or magic != MAGIC:
        raise ValueError("not a thumbnail frame (version %d magic %04x)" % (ver, magic))
    if sub == TH_SUB_REQ:
        _, _, _, scale, div, flags, target = struct.unpack(TH_REQ, body[:8])
        return {"sub": sub, "scale": scale, "div": div, "flags": flags, "target": target}
    if len(body) < 22:
        raise ValueError("thumbnail frame too short")
    f = {}
    (_, f["sub"], _, f["machine"], f["flags"], f["scale"], f["enc"], f["frame"], f["row"],
     f["nlines"], f["width"], f["height"], f["payload_bytes"]) = struct.unpack(TH_HDR, body[:22])
    if f["sub"] != TH_SUB_LINES:
        return f
    data = body[22:22 + f["payload_bytes"]]
    if len(data) != f["payload_bytes"]:
        raise ValueError("thumbnail payload truncated")
    lines, i, w = [], 0, f["width"]
    for _ in range(f["nlines"]):
        if f["enc"] == TH_ENC_RAW:
            line, i = data[i:i + 3 * w], i + 3 * w
        else:
            line = bytearray()
            while len(line) < 3 * w:
                if i + 4 > len(data) or data[i] == 0:
                    raise ValueError("bad RLE24 tuple")
                line += data[i + 1:i + 4] * data[i]
                i += 4
            line = bytes(line)
        if len(line) != 3 * w:
            raise ValueError("thumbnail line length")
        lines.append(line)
    if i != len(data):
        raise ValueError("thumbnail payload has extra bytes")
    f["lines"] = lines
    return f


def thumb_box(pixel, x0, y0, s, w, h):
    """Reference S x S box average (truncating) of pixel(x, y) -> (r, g, b),
    as thumb_capture computes it. Returns a list of RGB888 rows."""
    rows = []
    for ty in range(h):
        row = bytearray()
        for tx in range(w):
            acc = [0, 0, 0]
            for j in range(s):
                for i in range(s):
                    p = pixel(x0 + s * tx + i, y0 + s * ty + j)
                    for c in range(3):
                        acc[c] += p[c]
            row += bytes(a // (s * s) for a in acc)
        rows.append(bytes(row))
    return rows


# ------------------------------------------- self-test (make test-sw)
# ------------------------------------------- cross-board KVM (ADR 0005 s11, ADR 0015, issue 0044)
KVM_ANNOUNCE, KVM_CTRL, KVM_RASTER, KVM_STATUS = 4, 5, 6, 7
KCF_KBD, KCF_VIDEO = 0x01, 0x02                       # KVM_CTRL flags (b0 = b1 = 0: release)
KSF_POWERED, KSF_KBD, KSF_STREAM, KSF_VIDEO = 0x01, 0x02, 0x04, 0x08   # KVM_STATUS flags
KVM_ANN_FMT = ">BBHBBBBI4x"                           # 16 bytes
KVM_CTRL_FMT = ">BBHBBH10sBxH"                        # 22 bytes
KVM_STATUS_FMT = ">BBHBBH12sH"                        # 22 bytes
KVM_RASTER_PRE = ">BBHBBxx"                           # 8 bytes, then raster bytes 8..51
KVM_ANNOUNCE_MS, KVM_KNOWN_MS, KVM_CTRL_MS, KVM_TIMEOUT_MS, KVM_STATUS_MS = 500, 1500, 1, 100, 50


def key_bitmap(pressed_keys):
    """80-bit key bitmap bytes (KBD_SET order) from key numbers."""
    bits = 0
    for k in pressed_keys:
        bits |= 1 << k
    return bits.to_bytes(10, "little")


def kvm_announce(src, dip, flags, m0, m1, build_id, vlan=VLAN_DEFAULT):
    body = struct.pack(KVM_ANN_FMT, TH_VERSION, KVM_ANNOUNCE, MAGIC, dip, flags, m0, m1, build_id)
    return vlan_tag(eth(BCAST_MAC, src, ETH_THUMB, body), vlan)


def kvm_ctrl_body(machine, flags, epoch, keys=(), dip=0, seq=0):
    return struct.pack(KVM_CTRL_FMT, TH_VERSION, KVM_CTRL, MAGIC, machine, flags, epoch & 0xFFFF,
                       key_bitmap(keys), dip, seq & 0xFFFF)


def kvm_ctrl(dst, src, machine, flags, epoch, keys=(), dip=0, seq=0, vlan=VLAN_DEFAULT):
    return vlan_tag(eth(dst, src, ETH_THUMB, kvm_ctrl_body(machine, flags, epoch, keys, dip, seq)), vlan)


def kvm_status(dst, src, machine, flags, epoch, leds=bytes(12), seq=0, vlan=VLAN_DEFAULT):
    body = struct.pack(KVM_STATUS_FMT, TH_VERSION, KVM_STATUS, MAGIC, machine, flags, epoch & 0xFFFF,
                       bytes(leds), seq & 0xFFFF)
    return vlan_tag(eth(dst, src, ETH_THUMB, body), vlan)


def kvm_raster(dst, src, machine, epoch, frame, line, h_total, v_total, pixels, hs_start=0, hs_end=0,
               flags=0, v_active=0, uart_rx_seq=0, uart_hist=b"", vlan=VLAN_DEFAULT):
    """One KVM_RASTER line frame (no FCS): 8-byte prefix + raster datagram
    bytes 8.. (ADR 0005 s8; RAW888 always)."""
    r = encode_raster(0, frame, line, h_total, v_total, pixels, hs_start, hs_end, flags, uart_rx_seq,
                      uart_hist, rle=False, v_active=v_active)[HDR_LEN:]
    body = struct.pack(KVM_RASTER_PRE, TH_VERSION, KVM_RASTER, MAGIC, machine, epoch & 0xFF) + r
    return vlan_tag(eth(dst, src, ETH_THUMB, body), vlan)


def decode_kvm(body):
    """body: Ethernet payload after the 14-byte header (tag removed)."""
    if len(body) < 8 or body[0] != TH_VERSION or struct.unpack(">H", body[2:4])[0] != MAGIC:
        raise ValueError("not a KVM frame")
    sub = body[1]
    f = {"sub": sub}
    if sub == KVM_ANNOUNCE:
        (_, _, _, f["dip"], f["flags"], f["m0"], f["m1"], f["build_id"]) = struct.unpack(KVM_ANN_FMT, body[:16])
    elif sub == KVM_CTRL:
        (_, _, _, f["machine"], f["flags"], f["epoch"], kb, f["dip"], f["seq"]) = \
            struct.unpack(KVM_CTRL_FMT, body[:22])
        bits = int.from_bytes(kb, "little")
        f["keys"] = [k for k in range(80) if bits >> k & 1]
    elif sub == KVM_STATUS:
        (_, _, _, f["machine"], f["flags"], f["epoch"], f["leds"], f["seq"]) = \
            struct.unpack(KVM_STATUS_FMT, body[:22])
    elif sub == KVM_RASTER:
        (_, _, _, f["machine"], f["epoch8"]) = struct.unpack(KVM_RASTER_PRE, body[:8])
        f.update(decode_raster(body[8:]))
    else:
        raise ValueError("unknown KVM subtype %d" % sub)
    return f


def selftest():
    """Byte-exact checks of the thumbnail relay extensions (issue 0060;
    hardweb docs/hwvs_implementation.md section 7). Returns 0 when passing."""
    errors = []

    def want(name, got, hexs):
        if got != bytes.fromhex(hexs):
            errors.append("%s: %s != %s" % (name, got.hex(" "), hexs))

    # today's request (untargeted 1/2, divisor 2) and the section 7 example
    want("request untargeted", thumb_request_body(TH_SCALE_HALF, 2), "01 01 4D 36 01 02 00 00")
    want("request targeted", thumb_request_body(TH_SCALE_FULL, 1, TH_RF_TARGETED | TH_RF_PRIORITY, 5),
         "01 01 4D 36 03 01 03 05")
    d = decode_thumb(bytes.fromhex("01014D3603010305"))
    if (d["scale"], d["div"], d["flags"], d["target"]) != (3, 1, 3, 5):
        errors.append("decode targeted request %r" % d)
    # 802.1Q: TPID 0x8100, PCP 0, VID 1650 (0x672) after the source MAC
    src = mac("02:4D:36:35:00:00")
    r = thumb_request(src, TH_SCALE_HALF, 2, vlan=VLAN_DEFAULT)
    want("tagged request", r, "ffffffffffff 024d36350000 8100 0672 88b5 01014d3601020000")
    if vlan_untag(r) != (VLAN_DEFAULT, thumb_request(src, TH_SCALE_HALF, 2)):
        errors.append("vlan_untag")
    if vlan_untag(thumb_request(src))[0] is not None:
        errors.append("untagged frame reported tagged")
    if len(with_fcs(r)) != 64:
        errors.append("tagged request not padded to 60 + FCS")
    # scale 3 lines frame: width = active width, height = active height
    line = bytes([1, 2, 3]) * 720
    f = thumb_frame(src, src, 1, 9, 479, [line], TH_SCALE_FULL, 480, vlan=VLAN_DEFAULT)
    vid, u = vlan_untag(f)
    t = decode_thumb(u[14:])
    if vid != VLAN_DEFAULT or (t["scale"], t["width"], t["height"], t["row"], t["enc"]) != (3, 720, 480, 479, 1) \
            or t["lines"] != [line] or t["payload_bytes"] != 12:
        errors.append("scale 3 lines frame %r" % {k: v for k, v in t.items() if k != "lines"})
    # link block (issue 0070): speed in rx_link_flags b3:2, attempts in byte 139
    lk = dict(rx_phase_pos=1, rx_eye_width=2, rx_hunts=0x0304, rx_bad_frames=0x0506,
              rx_link_flags=RXF_LOCKED | (LINK_SPEED_1000 << 2), rx_reneg=7)
    hlk = dict(hb_seq=1, boot_id=2, build_id=3, dna=4, topo_index=0, topo_count=1, dip=0, link_flags=0,
               caps=0, cfg_gen=0, target_flags=0, kbd_owner=0, kbd_policy=0, selected=0, kbd_eff=0,
               kbd_udp=0, kbd_phys=0, phys_change=0, phys_type=0, jtag_status=0, jtag_next_seq=0,
               uart_rx_seq=0, uart_tx_acc=0, rx_rejects=0, tx_drops=0, dut_leds=bytes(12),
               video_flags=0, h_total=0, v_total=0, h_active=0, v_active=0, pixel_clock_hz=0,
               frames_captured=0, raster_lines_dropped=0, tmds_decode_errors=0, **lk)
    p = encode_heartbeat(0, hlk)
    if len(p) != 140 or p[132:140] != bytes([1, 2, 3, 4, 5, 6, 0x0E, 7]):
        errors.append("link block layout %s" % p[132:].hex(" "))
    else:
        d = decode_heartbeat(p[8:])
        if any(d[k] != v for k, v in lk.items()) or d["link_speed"] != LINK_SPEED_1000:
            errors.append("link block round trip %r" % d)
    # heartbeat relay block (issue 0061): offsets 160..187 of the datagram
    hb = dict(hb_seq=1, boot_id=2, build_id=3, dna=4, topo_index=0, topo_count=1, dip=0, link_flags=0,
              caps=0, cfg_gen=0, target_flags=0, kbd_owner=0, kbd_policy=0, selected=0, kbd_eff=0,
              kbd_udp=0, kbd_phys=0, phys_change=0, phys_type=0, jtag_status=0, jtag_next_seq=0,
              uart_rx_seq=0, uart_tx_acc=0, rx_rejects=0, tx_drops=0, dut_leds=bytes(12),
              video_flags=0, h_total=0, v_total=0, h_active=0, v_active=0, pixel_clock_hz=0,
              frames_captured=0, raster_lines_dropped=0, tmds_decode_errors=0, rx_phase_pos=0,
              rx_eye_width=0, rx_hunts=0, rx_bad_frames=0, rx_link_flags=0, mem_flags=0, mem_errors=0,
              mem_dq_fail=0, mem_test_kib=0, mem_first_err=0, shd_flags=0, shd_revision=0,
              shd_features=0, shd_sense=0, shd_hdmi=0, shd_pwr=0, shd_i2c_errors=0)
    rl = {k: i + 1 for i, k in enumerate(RELAY_FIELDS)}
    p = encode_heartbeat(0, dict(hb, **rl))
    if len(p) != 188 or p[160:162] != b"\x00\x01" or p[182:184] != b"\x00\x0c" or p[184:188] != bytes([13, 14, 15, 16]):
        errors.append("relay block layout %s" % p[160:].hex(" "))
    elif any(decode_heartbeat(p[8:])[k] != v for k, v in rl.items()):
        errors.append("relay block round trip")
    # relay receive load (relay-rx-speed): offsets 188..195
    rx = dict(rl_fifo_hwm=0x1234, rl_wr_stall=0xFFFF, rl_mem_wait=2, rl_wf_hwm=0x80, rl_fifo_aw=14)
    p = encode_heartbeat(0, dict(hb, **rl, **rx))
    if len(p) != 196 or p[188:196] != bytes([0x12, 0x34, 0xFF, 0xFF, 0, 2, 0x80, 14]):
        errors.append("relay receive load layout %s" % p[188:].hex(" "))
    elif any(decode_heartbeat(p[8:])[k] != v for k, v in dict(rl, **rx).items()):
        errors.append("relay receive load round trip")
    # network block (issue 0062): offsets 196..199
    nb = dict(host_vlan=1650, host_vlan_drops=0x0102)
    p = encode_heartbeat(0, dict(hb, **rl, **rx, **nb))
    if len(p) != 200 or p[196:200] != bytes([0x06, 0x72, 0x01, 0x02]):
        errors.append("network block layout %s" % p[196:].hex(" "))
    elif any(decode_heartbeat(p[8:])[k] != v for k, v in nb.items()):
        errors.append("network block round trip")
    # VLAN identity (issue 0063): offsets 200..207
    vi = dict(vlan_ip=vlan_ident(VLAN_BASE_DEFAULT, 3), vlan=1650, vlan_hits=0xFFFE)
    p = encode_heartbeat(0, dict(hb, **rl, **rx, **nb, **vi))
    if len(p) != 208 or p[200:208] != bytes([10, 231, 50, 19, 0x06, 0x72, 0xFF, 0xFE]):
        errors.append("VLAN identity layout %s" % p[200:].hex(" "))
    elif any(decode_heartbeat(p[8:])[k] != v for k, v in vi.items()):
        errors.append("VLAN identity round trip")
    # neighbour block (issue 0069): offsets 208..235
    nbf = dict(nb_flags=NBF_BUILD | NBF_PRESENT, nb_role=NB_SECONDARY, nb_peer_dip=0x21, nb_peer_role=1,
               nb_peer_dna=0x0123456789ABCDEF, nb_peer_build=0xC0DE0069, nb_rx_frames=0x0102,
               nb_crc_errs=3, nb_uart_errs=4, nb_fmt_errs=5, nb_tx_frames=0xFFFF, nb_peer_seq=0x0A0B)
    p = encode_heartbeat(0, dict(hb, **rl, **rx, **nb, **vi, **nbf))
    if len(p) != 236 or p[208:212] != bytes([3, 2, 0x21, 1]) or p[212:220] != bytes.fromhex("0123456789abcdef") \
            or p[220:224] != bytes.fromhex("c0de0069") or p[224:236] != bytes.fromhex("0102 0003 0004 0005 ffff 0a0b"):
        errors.append("neighbour block layout %s" % p[208:].hex(" "))
    elif any(decode_heartbeat(p[8:])[k] != v for k, v in nbf.items()):
        errors.append("neighbour block round trip")
    # neighbour link frames (ADR 0007): CRC check value, HELLO layout
    if crc16_ccitt(b"123456789") != 0x29B1:
        errors.append("crc16_ccitt check value %04x" % crc16_ccitt(b"123456789"))
    hf = nb_hello(0x21, NB_PRIMARY, NBH_PRESENT, 0x0123456789ABCDEF, 0xC0DE0069, 0x11223344, 5)
    if len(hf) != 35 or hf[:5] != bytes.fromhex("a55a01001c") or hf[5:11] != bytes.fromhex("4e4201210101"):
        errors.append("HELLO layout %s" % hf.hex(" "))
    hd = nb_decode(hf)
    if not hd["crc_ok"] or (hd["dna"], hd["seq"], hd["boot_id"]) != (0x0123456789ABCDEF, 5, 0x11223344):
        errors.append("HELLO round trip %r" % hd)
    if nb_decode(hf[:-1] + bytes([hf[-1] ^ 1]))["crc_ok"]:
        errors.append("HELLO bad CRC accepted")
    if vlan_ident(ip("10.231.50.0"), 0) != ip("10.231.50.16") or vlan_ident(ip("10.231.50.0"), 15) != \
            ip("10.231.50.31") or vlan_ident(ip("10.231.50.0"), 0, vid=0) != bytes(4):
        errors.append("vlan_ident")
    # host VLAN tag on a heartbeat (issue 0062): TPID 0x8100, PCP 0, VID
    t = vlan_tag(eth(BCAST_MAC, BCAST_MAC, 0x0800, bytes(46)), 1650)
    if t[12:16] != bytes([0x81, 0x00, 0x06, 0x72]) or vlan_untag(t)[0] != 1650:
        errors.append("host VLAN tag %s" % t[12:16].hex())
    # cross-board KVM (issue 0044, ADR 0005 section 11)
    want("KVM_CTRL example", kvm_ctrl_body(5, KCF_KBD, 7, [10], 0x10, 1),
         "01 05 4D 36 05 01 00 07 00 04 00 00 00 00 00 00 00 00 10 00 00 01")
    a = kvm_announce(src, 0x10, 0x0B, 0, 3, 0xC0DE0001)
    vid, u = vlan_untag(a)
    d = decode_kvm(u[14:])
    if vid != VLAN_DEFAULT or u[:6] != BCAST_MAC or len(u) != 30 or \
            (d["dip"], d["flags"], d["m0"], d["m1"], d["build_id"]) != (0x10, 0x0B, 0, 3, 0xC0DE0001):
        errors.append("KVM announce %r" % d)
    st = kvm_status(src, src, 3, KSF_POWERED | KSF_KBD, 0xFFFE, bytes(range(12)), 9)
    d = decode_kvm(vlan_untag(st)[1][14:])
    if (d["machine"], d["flags"], d["epoch"], d["leds"], d["seq"]) != (3, 3, 0xFFFE, bytes(range(12)), 9):
        errors.append("KVM status %r" % d)
    px = bytes((i * 7) & 255 for i in range(3 * 720))
    r = kvm_raster(src, src, 3, 0x1234, 77, 5, 858, 525, px, 736, 798, 0x40, 480)
    vid, u = vlan_untag(r)
    d = decode_kvm(u[14:])
    if len(with_fcs(r)) != 2234 or u[14:22] != bytes.fromhex("01064d3603340000") or \
            (d["frame"], d["line"], d["h_total"], d["active_count"], d["hs_start"], d["pixels"]) != \
            (77, 5, 858, 720, 736, px):
        errors.append("KVM raster layout")
    # heartbeat KVM block (issue 0044): offsets 236..263
    kv = dict(kvm_flags=KVF_BUILD | KVF_ENABLED | KVF_KBD_REMOTE, kvm_kbd_machine=5, kvm_vid_machine=0xFF,
              kvm_remote=KVR_STATUS, kvm_known=0x80000020, kvm_epoch=0x0102, kvm_tx_ctrl=3, kvm_rx_ctrl=4,
              kvm_rx_stale=5, kvm_kbd_timeouts=6, kvm_lines=7, kvm_missing=8, kvm_late=9, kvm_resyncs=10,
              kvm_phase=-2, kvm_trim=45)
    p = encode_heartbeat(0, dict(hb, **rl, **rx, **nb, **vi, **nbf, **kv))
    if len(p) != 264 or p[236:244] != bytes([0x07, 5, 0xFF, 0x08, 0x80, 0, 0, 0x20]) or \
            p[244:248] != bytes([1, 2, 0, 3]) or p[262:264] != bytes([0xFE, 45]):
        errors.append("KVM block layout %s" % p[236:].hex(" "))
    elif any(decode_heartbeat(p[8:])[k] != v for k, v in kv.items()):
        errors.append("KVM block round trip")
    for e in errors:
        print("ERROR:", e)
    print("netproto selftest", "FAILED" if errors else "PASSED")
    return 1 if errors else 0


if __name__ == "__main__":
    import sys
    sys.exit(selftest())
