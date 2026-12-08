/* dutproto.c - wire protocol v1 encode/decode. LGPL-2.1-or-later. */
#include "dutproto.h"

#include <math.h>
#include <stdio.h>
#include <string.h>
#include <strings.h>

size_t dp_encode_hdr(uint8_t *buf, uint8_t type, uint16_t plen, uint8_t dut)
{
  dp_put16(buf, DP_MAGIC);
  buf[2] = DP_VERSION;
  buf[3] = type;
  dp_put16(buf + 4, plen);
  buf[6] = dut;
  buf[7] = 0;
  return DP_HDR_LEN + plen;
}

size_t dp_encode_mgmt_set(uint8_t *buf, uint8_t dut, uint16_t cmd_id, uint16_t key,
                          const uint8_t *value, uint16_t vlen)
{
  if (vlen > 18)
    return 0;
  uint8_t *p = buf + DP_HDR_LEN;
  dp_put16(p, cmd_id);
  dp_put16(p + 2, key);
  dp_put16(p + 4, vlen);
  if (vlen)
    memcpy(p + 6, value, vlen);
  return dp_encode_hdr(buf, DP_T_MGMT_SET, 6 + vlen, dut);
}

size_t dp_encode_kbd_set(uint8_t *buf, uint8_t dut, const uint8_t bitmap[10])
{
  memcpy(buf + DP_HDR_LEN, bitmap, 10);
  return dp_encode_hdr(buf, DP_T_KBD_SET, 10, dut);
}

size_t dp_encode_uart_tx(uint8_t *buf, uint8_t dut, uint32_t offset, uint16_t cmd_id,
                         uint8_t flags, const uint8_t *data, uint16_t len)
{
  if (len > DP_UART_TX_MAX)
    return 0;
  uint8_t *p = buf + DP_HDR_LEN;
  dp_put32(p, offset);
  dp_put16(p + 4, cmd_id);
  p[6] = flags;
  p[7] = 0;
  dp_put16(p + 8, len);
  if (len)
    memcpy(p + 10, data, len);
  return dp_encode_hdr(buf, DP_T_UART_TX, 10 + len, dut);
}

uint32_t dp_jtag_max_bits_for_mtu(unsigned mtu)
{
  if (mtu < DP_MTU_MIN)
    return 0;
  /* 28 + 8 + 16 + 2 * ceil(bits / 8) <= mtu */
  uint32_t nb = (mtu - DP_IP_UDP_OVERHEAD - DP_HDR_LEN - DP_JTAG_REQ_FIXED) / 2;
  uint32_t bits = nb * 8;
  return bits > DP_JTAG_MAX_BITS ? DP_JTAG_MAX_BITS : bits;
}

size_t dp_encode_jtag_req(uint8_t *buf, uint8_t dut, uint32_t seq, uint32_t half,
                          uint16_t report_us, uint16_t flags, uint32_t bits,
                          const uint8_t *tms, const uint8_t *tdi)
{
  if (bits == 0 || bits > DP_JTAG_MAX_BITS)
    return 0;
  uint32_t nb = (bits + 7) / 8;
  uint8_t *p = buf + DP_HDR_LEN;
  dp_put32(p, seq);
  dp_put32(p + 4, half);
  dp_put16(p + 8, report_us);
  dp_put16(p + 10, flags);
  dp_put32(p + 12, bits);
  memcpy(p + 16, tms, nb);
  memcpy(p + 16 + nb, tdi, nb);
  /* unused high bits of the last byte are ignored by the FPGA; zero them
   * anyway so retransmissions are byte-identical */
  if (bits % 8) {
    uint8_t mask = (uint8_t)((1u << (bits % 8)) - 1);
    p[16 + nb - 1] &= mask;
    p[16 + 2 * nb - 1] &= mask;
  }
  return dp_encode_hdr(buf, DP_T_JTAG_REQ, (uint16_t)(16 + 2 * nb), dut);
}

int dp_parse_hdr(const uint8_t *buf, size_t len, dp_hdr_t *h)
{
  if (len < DP_HDR_LEN)
    return -1;
  h->magic = dp_get16(buf);
  h->version = buf[2];
  h->type = buf[3];
  h->length = dp_get16(buf + 4);
  h->dut = buf[6];
  h->flags = buf[7];
  if (h->magic != DP_MAGIC || h->version != DP_VERSION || (size_t)h->length + DP_HDR_LEN != len)
    return -1;
  return 0;
}

int dp_decode_heartbeat(const uint8_t *p, size_t len, dp_heartbeat_t *hb)
{
  if (len < 100)
    return -1;
  hb->hb_seq = dp_get32(p + 0);
  hb->boot_id = dp_get32(p + 4);
  hb->build_id = dp_get32(p + 8);
  hb->dna = (uint64_t)dp_get32(p + 12) << 32 | dp_get32(p + 16);
  hb->topo_index = p[20];
  hb->topo_count = p[21];
  hb->dip = p[22];
  hb->link_flags = p[23];
  hb->caps = dp_get32(p + 24);
  hb->cfg_gen = dp_get32(p + 28);
  hb->target_flags = p[32];
  hb->kbd_owner = p[33];
  hb->kbd_policy = p[34];
  hb->selected = p[35];
  memcpy(hb->kbd_eff, p + 36, 10);
  memcpy(hb->kbd_udp, p + 46, 10);
  memcpy(hb->kbd_phys, p + 56, 10);
  hb->phys_change = dp_get16(p + 66);
  hb->phys_type = p[68];
  hb->jtag_status = p[69];
  hb->jtag_next_seq = dp_get32(p + 70);
  hb->uart_rx_seq = dp_get32(p + 74);
  hb->uart_tx_acc = dp_get32(p + 78);
  hb->rx_rejects = dp_get16(p + 82);
  hb->tx_drops = dp_get16(p + 84);
  memcpy(hb->dut_leds, p + 86, 12);
  hb->addr_src = p[98];
  hb->dut_id = p[99];
  hb->has_video = len >= 124;
  if (hb->has_video) {
    hb->video_flags = p[100];
    hb->console_screen = p[101];
    hb->h_total = dp_get16(p + 102);
    hb->v_total = dp_get16(p + 104);
    hb->h_active = dp_get16(p + 106);
    hb->v_active = dp_get16(p + 108);
    hb->pixel_clock_hz = dp_get32(p + 110);
    hb->frames_captured = dp_get32(p + 114);
    hb->raster_lines_dropped = dp_get16(p + 118);
    hb->tmds_decode_errors = dp_get16(p + 120);
  } else {
    hb->video_flags = 0;
    hb->console_screen = 0;
    hb->h_total = hb->v_total = hb->h_active = hb->v_active = 0;
    hb->pixel_clock_hz = hb->frames_captured = 0;
    hb->raster_lines_dropped = hb->tmds_decode_errors = 0;
  }
  hb->has_link = len >= 132;
  if (hb->has_link) {
    hb->rx_phase_pos = p[124];
    hb->rx_eye_width = p[125];
    hb->rx_hunts = dp_get16(p + 126);
    hb->rx_bad_frames = dp_get16(p + 128);
    hb->rx_link_flags = p[130];
    hb->rx_reneg = p[131];
    hb->link_speed = (p[130] >> DP_RXF_SPEED_SHIFT) & 3;
  } else {
    hb->rx_phase_pos = hb->rx_eye_width = hb->rx_link_flags = 0;
    hb->rx_reneg = hb->link_speed = 0;
    hb->rx_hunts = hb->rx_bad_frames = 0;
  }
  hb->has_mem = len >= 144;
  if (hb->has_mem) {
    hb->mem_flags = p[132];
    hb->vio_dips = p[133];   /* issue 0071 */
    hb->mem_errors = dp_get16(p + 134);
    hb->mem_dq_fail = dp_get16(p + 136);
    hb->mem_test_kib = dp_get16(p + 138);
    hb->mem_first_err = dp_get32(p + 140);
  } else {
    hb->mem_flags = hb->vio_dips = 0;
    hb->mem_errors = hb->mem_dq_fail = hb->mem_test_kib = 0;
    hb->mem_first_err = 0;
  }
  hb->has_shield = len >= 152;
  if (hb->has_shield) {
    hb->shd_flags = p[144];
    hb->shd_revision = p[145];
    hb->shd_features = p[146];
    hb->shd_sense = p[147];
    hb->shd_hdmi = p[148];
    hb->shd_pwr = p[149];
    hb->shd_i2c_errors = dp_get16(p + 150);
  } else {
    hb->shd_flags = hb->shd_revision = hb->shd_features = hb->shd_sense = 0;
    hb->shd_hdmi = hb->shd_pwr = 0;
    hb->shd_i2c_errors = 0;
  }
  hb->has_relay = len >= 180;
  if (hb->has_relay) {
    uint16_t *c[12] = {&hb->rl_req_sent,  &hb->rl_req_full,   &hb->rl_rx_req,    &hb->rl_rx_lines,
                       &hb->rl_rx_bad,    &hb->rl_rx_ovf,     &hb->rl_rx_nosrc,  &hb->rl_rx_vlan,
                       &hb->rl_rx_long,   &hb->rl_rx_foreign, &hb->rl_full_pics, &hb->rl_full_swaps};
    for (int i = 0; i < 12; i++)
      *c[i] = dp_get16(p + 152 + 2 * i);
    hb->rl_flags = p[176];
    hb->rl_last_machine = p[177];
    hb->rl_last_scale = p[178];
    hb->rl_full_age = p[179];
  } else {
    hb->rl_req_sent = hb->rl_req_full = hb->rl_rx_req = hb->rl_rx_lines = 0;
    hb->rl_rx_bad = hb->rl_rx_ovf = hb->rl_rx_nosrc = hb->rl_rx_vlan = 0;
    hb->rl_rx_long = hb->rl_rx_foreign = hb->rl_full_pics = hb->rl_full_swaps = 0;
    hb->rl_flags = hb->rl_last_scale = hb->rl_full_age = 0;
    hb->rl_last_machine = 0xFF;
  }
  hb->has_rxload = len >= 188;
  if (hb->has_rxload) {
    hb->rl_fifo_hwm = dp_get16(p + 180);
    hb->rl_wr_stall = dp_get16(p + 182);
    hb->rl_mem_wait = dp_get16(p + 184);
    hb->rl_wf_hwm = p[186];
    hb->rl_fifo_aw = p[187];
  } else {
    hb->rl_fifo_hwm = hb->rl_wr_stall = hb->rl_mem_wait = 0;
    hb->rl_wf_hwm = hb->rl_fifo_aw = 0;
  }
  hb->has_net = len >= 192;
  if (hb->has_net) {
    hb->host_vlan = dp_get16(p + 188);
    hb->host_vlan_drops = dp_get16(p + 190);
  } else {
    hb->host_vlan = hb->host_vlan_drops = 0;
  }
  hb->has_vident = len >= 200;
  if (hb->has_vident) {
    memcpy(hb->vlan_ip, p + 192, 4);
    hb->vlan = dp_get16(p + 196);
    hb->vlan_hits = dp_get16(p + 198);
  } else {
    memset(hb->vlan_ip, 0, 4);
    hb->vlan = hb->vlan_hits = 0;
  }
  hb->has_nb = len >= 228;
  if (hb->has_nb) {
    hb->nb_flags = p[200];
    hb->nb_role = p[201];
    hb->nb_peer_dip = p[202];
    hb->nb_peer_role = p[203];
    hb->nb_peer_dna = ((uint64_t)dp_get32(p + 204) << 32) | dp_get32(p + 208);
    hb->nb_peer_build = dp_get32(p + 212);
    hb->nb_rx_frames = dp_get16(p + 216);
    hb->nb_crc_errs = dp_get16(p + 218);
    hb->nb_uart_errs = dp_get16(p + 220);
    hb->nb_fmt_errs = dp_get16(p + 222);
    hb->nb_tx_frames = dp_get16(p + 224);
    hb->nb_peer_seq = dp_get16(p + 226);
  } else {
    hb->nb_flags = hb->nb_role = hb->nb_peer_dip = hb->nb_peer_role = 0;
    hb->nb_peer_dna = 0;
    hb->nb_peer_build = 0;
    hb->nb_rx_frames = hb->nb_crc_errs = hb->nb_uart_errs = hb->nb_fmt_errs = 0;
    hb->nb_tx_frames = hb->nb_peer_seq = 0;
  }
  hb->has_kvm = len >= 256;
  if (hb->has_kvm) {
    hb->kvm_flags = p[228];
    hb->kvm_kbd_machine = p[229];
    hb->kvm_vid_machine = p[230];
    hb->kvm_remote = p[231];
    hb->kvm_known = dp_get32(p + 232);
    hb->kvm_epoch = dp_get16(p + 236);
    hb->kvm_tx_ctrl = dp_get16(p + 238);
    hb->kvm_rx_ctrl = dp_get16(p + 240);
    hb->kvm_rx_stale = dp_get16(p + 242);
    hb->kvm_kbd_timeouts = dp_get16(p + 244);
    hb->kvm_lines = dp_get16(p + 246);
    hb->kvm_missing = dp_get16(p + 248);
    hb->kvm_late = dp_get16(p + 250);
    hb->kvm_resyncs = dp_get16(p + 252);
    hb->kvm_phase = (int8_t)p[254];
    hb->kvm_trim = (int8_t)p[255];
  } else {
    hb->kvm_flags = hb->kvm_remote = 0;
    hb->kvm_kbd_machine = hb->kvm_vid_machine = 0xFF;
    hb->kvm_known = 0;
    hb->kvm_epoch = hb->kvm_tx_ctrl = hb->kvm_rx_ctrl = hb->kvm_rx_stale = 0;
    hb->kvm_kbd_timeouts = hb->kvm_lines = hb->kvm_missing = hb->kvm_late = hb->kvm_resyncs = 0;
    hb->kvm_phase = hb->kvm_trim = 0;
  }
  return 0;
}

const char *dp_nb_role_name(unsigned role)
{
  static const char *const names[] = {"standalone", "primary", "secondary"};
  return role < 3 ? names[role] : "?";
}

int dp_decode_raster(const uint8_t *p, size_t len, dp_raster_t *r)
{
  if (len < DP_RASTER_HDR_LEN - DP_HDR_LEN)
    return -1;
  r->version = p[0];
  if (r->version != DP_RASTER_VERSION)
    return -1;
  r->encoding = p[1];
  r->flags = p[2];
  r->frame = dp_get32(p + 4);
  r->line = dp_get16(p + 8);
  r->h_total = dp_get16(p + 10);
  r->v_total = dp_get16(p + 12);
  r->active_count = dp_get16(p + 14);
  r->v_active = dp_get16(p + 16);
  r->hs_start = dp_get16(p + 18);
  r->hs_end = dp_get16(p + 20);
  r->payload_bytes = dp_get16(p + 22);
  r->uart_rx_seq = dp_get32(p + 24);
  memcpy(r->uart_rx_history, p + 28, 16);
  r->payload = p + 44;
  if ((size_t)44 + r->payload_bytes > len || r->active_count > DP_RASTER_MAX_PX)
    return -1;
  if (r->encoding == DP_ENC_RAW && r->payload_bytes != 3u * r->active_count)
    return -1;
  if (r->encoding == DP_ENC_RLE24 && r->payload_bytes % 4)
    return -1;
  if (r->encoding > DP_ENC_RLE24)
    return -1;
  return 0;
}

int dp_raster_pixels(const dp_raster_t *r, uint8_t *out, size_t cap)
{
  size_t need = 3u * r->active_count;
  if (need > cap)
    return -1;
  if (r->encoding == DP_ENC_RAW) {
    if (r->payload_bytes != need)
      return -1;
    memcpy(out, r->payload, need);
    return r->active_count;
  }
  size_t o = 0;
  for (size_t i = 0; i + 4 <= r->payload_bytes; i += 4) {
    uint8_t c = r->payload[i];
    if (c == 0 || o + 3u * c > need)
      return -1;
    for (uint8_t k = 0; k < c; k++, o += 3)
      memcpy(out + o, r->payload + i + 1, 3);
  }
  return o == need ? (int)r->active_count : -1;
}

int dp_decode_snapshot(const uint8_t *p, size_t len, dp_snapshot_t *s)
{
  if (len < 680)
    return -1;
  s->boot_id = dp_get32(p + 0);
  s->snap_seq = dp_get32(p + 4);
  s->rx_seq = dp_get32(p + 8);
  s->tx_accepted = dp_get32(p + 12);
  s->tx_emitted = dp_get32(p + 16);
  s->tx_free = dp_get16(p + 20);
  s->framing_errors = dp_get16(p + 22);
  s->rx_overflows = dp_get16(p + 24);
  s->tx_rejects = dp_get16(p + 26);
  s->clear_gen = dp_get16(p + 28);
  s->rx_seq_at_clear = dp_get32(p + 30);
  s->baud_nco = dp_get32(p + 34);
  memcpy(s->rx_history, p + 40, 512);
  memcpy(s->tx_history, p + 552, 128);
  return 0;
}

int dp_decode_jtag_resp(const uint8_t *p, size_t len, dp_jtag_resp_t *r)
{
  if (len < 16)
    return -1;
  r->seq = dp_get32(p);
  r->next_seq = dp_get32(p + 4);
  r->status = p[8];
  r->target = p[9];
  r->tdo_bytes = dp_get16(p + 10);
  r->bit_count = dp_get32(p + 12);
  if (r->tdo_bytes > sizeof r->tdo || len < 16u + r->tdo_bytes)
    return -1;
  memcpy(r->tdo, p + 16, r->tdo_bytes);
  return 0;
}

int dp_decode_ack(const uint8_t *p, size_t len, dp_ack_t *a)
{
  if (len < 10)
    return -1;
  a->cmd_id = dp_get16(p);
  a->key = dp_get16(p + 2);
  a->status = p[4];
  a->cfg_gen = dp_get32(p + 6);
  return 0;
}

uint32_t dp_baud_nco(double baud)
{
  return (uint32_t)llround(baud * 4294967296.0 / DP_CLK_HZ);
}

/* C64/C65 matrix order: index = column * 8 + row (as mk2_to_mk1.vhdl) */
static const char *const key_names[80] = {
  "DEL", "RETURN", "RIGHT", "F7", "F1", "F3", "F5", "DOWN",
  "3", "W", "A", "4", "Z", "S", "E", "LSHIFT",
  "5", "R", "D", "6", "C", "F", "T", "X",
  "7", "Y", "G", "8", "B", "H", "U", "V",
  "9", "I", "J", "0", "M", "K", "O", "N",
  "PLUS", "P", "L", "MINUS", "PERIOD", "COLON", "AT", "COMMA",
  "POUND", "ASTERISK", "SEMICOLON", "HOME", "RSHIFT", "EQUALS", "UPARROW", "SLASH",
  "1", "LEFTARROW", "CTRL", "2", "SPACE", "MEGA", "Q", "RUNSTOP",
  "NOSCROLL", "TAB", "ALT", "HELP", "F9", "F11", "F13", "ESC",
  "CAPSLOCK", "UP", "LEFT", "RESTORE", "DEL2", "RETURN2", "CAPSKEY", "K79",
};

int dp_key_by_name(const char *name)
{
  for (int i = 0; i < 80; i++)
    if (strcasecmp(name, key_names[i]) == 0)
      return i;
  return -1;
}

const char *dp_con_shown_name(int v)
{
  static const char *const names[] = {"editable", "no-video", "select", "passthrough", "relayed"};
  return (v >= 0 && v < 5) ? names[v] : "?";
}

const char *dp_link_speed_name(int v)
{
  static const char *const names[] = {"none", "10M", "100M", "1000M"};
  return (v >= 0 && v < 4) ? names[v] : "?";
}

const char *dp_key_name(int key)
{
  return (key >= 0 && key < 80) ? key_names[key] : "?";
}

/* ---------------------------------------------------------- thumbnails */
size_t dp_encode_thumb_request2(uint8_t *b, uint8_t scale, uint8_t div, uint8_t flags, uint8_t target)
{
  b[0] = DP_TH_VERSION;
  b[1] = DP_TH_SUB_REQ;
  dp_put16(b + 2, DP_MAGIC);
  b[4] = scale;
  b[5] = div;
  b[6] = flags;
  b[7] = target;
  return DP_TH_REQ_LEN;
}

size_t dp_encode_thumb_request(uint8_t *b, uint8_t scale, uint8_t div)
{
  return dp_encode_thumb_request2(b, scale, div, 0, 0);
}

int dp_decode_thumb(const uint8_t *p, size_t len, dp_thumb_t *t)
{
  memset(t, 0, sizeof *t);
  if (len < DP_TH_REQ_LEN || p[0] != DP_TH_VERSION || dp_get16(p + 2) != DP_MAGIC)
    return -1;
  t->subtype = p[1];
  if (t->subtype == DP_TH_SUB_REQ) {
    t->scale = p[4];
    t->div = p[5];
    t->rflags = p[6];
    t->target = p[7];
    return 0;
  }
  if (len < DP_TH_HDR_LEN || (t->subtype != DP_TH_SUB_LINES && t->subtype != DP_TH_SUB_NOSRC))
    return -1;
  t->machine = p[4];
  t->flags = p[5];
  t->scale = p[6];
  t->encoding = p[7];
  t->frame = dp_get32(p + 8);
  t->row = dp_get16(p + 12);
  t->nlines = dp_get16(p + 14);
  t->width = dp_get16(p + 16);
  t->height = dp_get16(p + 18);
  t->payload_bytes = dp_get16(p + 20);
  t->payload = p + DP_TH_HDR_LEN;
  if (t->subtype == DP_TH_SUB_NOSRC)
    return t->machine < 32 ? 0 : -1;
  if (t->machine >= 32 || (size_t)DP_TH_HDR_LEN + t->payload_bytes > len || t->encoding > DP_ENC_RLE24 ||
      (t->scale == DP_TH_SCALE_FULL ? (t->width == 0 || t->width > 1024 || t->height > 1080)
                                    : (!(t->width == DP_TH_MAX_W || t->width == DP_TH_MAX_W / 2) ||
                                       t->height > DP_TH_MAX_H)) ||
      t->nlines == 0 || t->row + t->nlines > t->height)
    return -1;
  return 0;
}

int dp_thumb_lines(const dp_thumb_t *t, uint8_t *out, size_t cap)
{
  size_t w3 = 3u * t->width, need = w3 * t->nlines, i = 0, o = 0;
  if (t->subtype != DP_TH_SUB_LINES || need > cap)
    return -1;
  if (t->encoding == DP_ENC_RAW) {
    if (t->payload_bytes != need)
      return -1;
    memcpy(out, t->payload, need);
    return t->nlines;
  }
  for (unsigned l = 0; l < t->nlines; l++) {
    size_t end = o + w3;
    while (o < end) {
      if (i + 4 > t->payload_bytes)
        return -1;
      uint8_t c = t->payload[i];
      if (c == 0 || o + 3u * c > end) /* runs never cross a line end */
        return -1;
      for (uint8_t k = 0; k < c; k++, o += 3)
        memcpy(out + o, t->payload + i + 1, 3);
      i += 4;
    }
  }
  return i == t->payload_bytes ? (int)t->nlines : -1;
}

static void kvm_target(char **p, char **end, const char *what, unsigned m, int remote, int reach)
{
  if (m == 0xFF)
    *p += snprintf(*p, (size_t)(*end - *p), "%s none", what);
  else
    *p += snprintf(*p, (size_t)(*end - *p), "%s m%u%s", what, m,
                   remote ? (reach ? " (remote)" : " (remote, UNREACHABLE)") : "");
  if (*p > *end)
    *p = *end;
}

void dp_kvm_summary(const dp_heartbeat_t *hb, char *out, size_t n)
{
  char *p = out, *end = out + n;
  if (!n)
    return;
  out[0] = 0;
  if (!hb->has_kvm)
    return;
  if (!(hb->kvm_flags & DP_KVF_ENABLED)) {
    snprintf(out, n, "off");
    return;
  }
  kvm_target(&p, &end, "kbd", hb->kvm_kbd_machine, hb->kvm_flags & DP_KVF_KBD_REMOTE,
             hb->kvm_flags & DP_KVF_KBD_REACH);
  kvm_target(&p, &end, " video", hb->kvm_vid_machine, hb->kvm_flags & DP_KVF_VID_REMOTE,
             hb->kvm_flags & DP_KVF_VID_REACH);
#define ADD(...)                                                                                             \
  do {                                                                                                       \
    if (p < end)                                                                                             \
      p += snprintf(p, (size_t)(end - p), __VA_ARGS__);                                                      \
    if (p > end)                                                                                             \
      p = end;                                                                                               \
  } while (0)
  if (hb->kvm_flags & DP_KVF_VID_REMOTE)
    ADD(" %s lines %u missing %u late %u resyncs %u phase %d px trim %d px/frame",
        (hb->kvm_flags & DP_KVF_LOCKED) ? "LOCKED" : "no-lock", hb->kvm_lines, hb->kvm_missing, hb->kvm_late,
        hb->kvm_resyncs, 8 * hb->kvm_phase, hb->kvm_trim);
  if (hb->kvm_remote & DP_KVR_STATUS)
    ADD(" status%s", (hb->kvm_remote & DP_KVR_POWERED) ? " powered" : " unpowered");
  ADD(" known");
  if (!hb->kvm_known)
    ADD(" -");
  for (int m = 0, first = 1; m < 32; m++)
    if (hb->kvm_known >> m & 1) {
      ADD("%sm%d", first ? " " : ",", m);
      first = 0;
    }
  if (hb->kvm_remote & (DP_KVR_DUT0 | DP_KVR_DUT1))
    ADD(" driven-by-remote%s%s", (hb->kvm_remote & DP_KVR_DUT0) ? " DUT0" : "",
        (hb->kvm_remote & DP_KVR_DUT1) ? " DUT1" : "");
  if (hb->kvm_flags & DP_KVF_STREAMING)
    ADD(" streaming DUT%u", (hb->kvm_remote & DP_KVR_STREAM_DUT1) ? 1 : 0);
  if (hb->kvm_remote & DP_KVR_CLASH)
    ADD(" MACHINE-CLASH");
  ADD(" ctrl tx %u rx %u stale %u timeouts %u", hb->kvm_tx_ctrl, hb->kvm_rx_ctrl, hb->kvm_rx_stale,
      hb->kvm_kbd_timeouts);
#undef ADD
}
