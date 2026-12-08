"""Silkscreen label placement for the generated boards (run inside pcbnew).

place() tries candidate positions in order and keeps the first where the
text's bounding box stays clear of every pad, every courtyard on the same
side, the board edge and the labels placed before it, so the DRC silk
checks (silk over copper / overlap / edge clearance) stay quiet. Coordinates
are Mimas mm (gen_pcb.py's frame); K converts them to board units.
"""
import pcbnew

MM = pcbnew.FromMM


class Placer:
    def __init__(self, board, K, inside, margin=0.25):
        """inside(x0, y0, x1, y1) -> True when a Mimas-mm box lies on the
        board with room to the edge."""
        self.board, self.K, self.inside, self.margin = board, K, inside, margin
        self.obst = {pcbnew.F_SilkS: [], pcbnew.B_SilkS: []}
        for fp in board.GetFootprints():
            for p in fp.Pads():
                b = p.GetBoundingBox()
                r = self._r(b)
                if p.IsOnLayer(pcbnew.F_Cu):
                    self.obst[pcbnew.F_SilkS].append(r)
                if p.IsOnLayer(pcbnew.B_Cu):
                    self.obst[pcbnew.B_SilkS].append(r)
            fp.BuildCourtyardCaches()
            for side, crt in ((pcbnew.F_SilkS, pcbnew.F_CrtYd), (pcbnew.B_SilkS, pcbnew.B_CrtYd)):
                c = fp.GetCourtyard(crt)
                if c.OutlineCount():
                    self.obst[side].append(self._r(c.BBox()))
        self.misses = []

    @staticmethod
    def _r(b):
        return (pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()), pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom()))

    def avoid(self, layer, rect_board_mm):
        self.obst[layer].append(rect_board_mm)

    def place(self, text, cands, size=1.0, rot=0, layer=pcbnew.F_SilkS, bold=False, required=True):
        t = pcbnew.PCB_TEXT(self.board)
        t.SetText(text)
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
        t.SetTextThickness(MM(size * (0.18 if bold else 0.15)))
        t.SetTextAngleDegrees(rot)
        if layer == pcbnew.B_SilkS:
            t.SetMirrored(True)
        m = self.margin
        for (x, y) in cands:
            t.SetPosition(self.K(x, y))
            r = self._r(t.GetBoundingBox())
            rm = (r[0] - m, r[1] - m, r[2] + m, r[3] + m)
            if any(rm[0] < o[2] and rm[2] > o[0] and rm[1] < o[3] and rm[3] > o[1] for o in self.obst[layer]):
                continue
            if not self.inside(*r):
                continue
            self.board.Add(t)
            self.obst[layer].append(r)
            return t
        if required:
            t.SetPosition(self.K(*cands[0]))
            r = t.GetBoundingBox()
            r = self._r(r)
            hit = [o for o in self.obst[layer] if r[0] < o[2] and r[2] > o[0] and r[1] < o[3] and r[3] > o[1]]
            self.misses.append('%s (at %s: inside %s, hits %s)' % (text, cands[0], self.inside(*r),
                                                                 [tuple(round(v, 1) for v in o) for o in hit[:3]]))
        return None


def grid(x0, x1, y0, y1, step=0.5):
    """Candidates scanning x then y, nearest to (x0, y0) first."""
    xs, ys = [], []
    n = int(abs(x1 - x0) / step) + 1
    xs = [x0 + (x1 - x0) * i / max(n - 1, 1) for i in range(n)]
    n = int(abs(y1 - y0) / step) + 1
    ys = [y0 + (y1 - y0) * i / max(n - 1, 1) for i in range(n)]
    return [(x, y) for x in xs for y in ys]
