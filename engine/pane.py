"""
tmux 風ペインレイアウト管理。
バイナリツリー構造で水平/垂直スプリットを管理する。
"""
from __future__ import annotations

DIVIDER_PX = 3


class Pane:
    """バイナリツリーの1ノード。葉はターミナル、内部ノードはスプリット。"""

    def __init__(self, term=None):
        self.term:   object        = term   # TerminalEmulator（葉のみ）
        self.split:  str | None    = None   # 'h'=左右, 'v'=上下, None=葉
        self.ratio:  float         = 0.5    # スプリット比率
        self.left:   Pane | None   = None   # 第1子（左/上）
        self.right:  Pane | None   = None   # 第2子（右/下）
        self.parent: Pane | None   = None

    @property
    def is_leaf(self) -> bool:
        return self.split is None

    # ── ツリー操作 ────────────────────────────────────────────────────────

    def split_here(self, direction: str, new_term) -> Pane:
        """この葉を direction ('h'|'v') で分割。新しい右/下ペインを返す。"""
        assert self.is_leaf, "葉ノードのみ分割可能"
        old_term   = self.term
        self.term  = None
        self.split = direction

        self.left  = Pane(old_term)
        self.right = Pane(new_term)
        self.left.parent  = self
        self.right.parent = self
        return self.right

    def remove(self) -> Pane | None:
        """
        この葉をツリーから削除。兄弟ノードが親の位置に昇格する。
        ルートが変わった場合は新しいルートを返す。それ以外は None。
        """
        p = self.parent
        if p is None:
            return None  # 最後のペインなので削除不可

        sibling = p.right if (p.left is self) else p.left
        gp = p.parent

        if gp is None:          # 親がルートの場合
            sibling.parent = None
            return sibling      # 兄弟が新ルートに
        else:
            if gp.left is p:
                gp.left = sibling
            else:
                gp.right = sibling
            sibling.parent = gp
            return None

    # ── 走査 ──────────────────────────────────────────────────────────────

    def leaves(self) -> list[Pane]:
        """全葉ノードをリストで返す（左から右の順）。"""
        if self.is_leaf:
            return [self]
        return self.left.leaves() + self.right.leaves()

    def index_of(self, target: Pane) -> int:
        ls = self.leaves()
        return ls.index(target) if target in ls else -1

    def leaf_at(self, n: int) -> Pane | None:
        ls = self.leaves()
        return ls[n] if 0 <= n < len(ls) else None

    # ── レイアウト計算 ────────────────────────────────────────────────────

    def calc_rects(self, x: int, y: int, w: int, h: int) -> dict[Pane, tuple]:
        """全葉の {pane: (x, y, w, h)} を返す。"""
        out: dict[Pane, tuple] = {}
        self._rects(x, y, w, h, out)
        return out

    def _rects(self, x, y, w, h, out):
        if self.is_leaf:
            out[self] = (x, y, w, h)
            return
        d = DIVIDER_PX
        if self.split == 'h':
            lw = max(40, int((w - d) * self.ratio))
            rw = max(40, w - lw - d)
            self.left._rects(x,          y, lw, h, out)
            self.right._rects(x + lw + d, y, rw, h, out)
        else:
            th = max(30, int((h - d) * self.ratio))
            bh = max(30, h - th - d)
            self.left._rects(x, y,          w, th, out)
            self.right._rects(x, y + th + d, w, bh, out)

    def dividers(self, x: int, y: int, w: int, h: int) -> list[tuple]:
        """全分割線の [(rect, node, is_h), ...] を返す。"""
        out: list[tuple] = []
        self._dividers(x, y, w, h, out)
        return out

    def _dividers(self, x, y, w, h, out):
        if self.is_leaf:
            return
        d = DIVIDER_PX
        if self.split == 'h':
            lw = max(40, int((w - d) * self.ratio))
            rw = max(40, w - lw - d)
            out.append(((x + lw, y, d, h), self, True))
            self.left._dividers(x,          y, lw, h, out)
            self.right._dividers(x + lw + d, y, rw, h, out)
        else:
            th = max(30, int((h - d) * self.ratio))
            bh = max(30, h - th - d)
            out.append(((x, y + th, w, d), self, False))
            self.left._dividers(x, y,          w, th, out)
            self.right._dividers(x, y + th + d, w, bh, out)

    def find_node_rect(self, target: Pane, x, y, w, h) -> tuple | None:
        """特定ノードの矩形を再帰探索する。"""
        if self is target:
            return (x, y, w, h)
        if self.is_leaf:
            return None
        d = DIVIDER_PX
        if self.split == 'h':
            lw = max(40, int((w - d) * self.ratio))
            rw = max(40, w - lw - d)
            r = self.left.find_node_rect(target, x, y, lw, h)
            if r: return r
            return self.right.find_node_rect(target, x + lw + d, y, rw, h)
        else:
            th = max(30, int((h - d) * self.ratio))
            bh = max(30, h - th - d)
            r = self.left.find_node_rect(target, x, y, w, th)
            if r: return r
            return self.right.find_node_rect(target, x, y + th + d, w, bh)

    # ── 隣接ペイン検索 ────────────────────────────────────────────────────

    def neighbor(self, direction: str) -> Pane | None:
        """指定方向 ('left'|'right'|'up'|'down') の最近接葉を返す。"""
        want_h   = direction in ('left', 'right')
        want_fwd = direction in ('right', 'down')

        node = self
        while node.parent is not None:
            p = node.parent
            if (p.split == 'h') == want_h:
                is_right = (p.right is node)
                if is_right != want_fwd:
                    sibling = p.right if not is_right else p.left
                    return sibling._nearest_leaf(want_fwd)
            node = node.parent
        return None

    def _nearest_leaf(self, prefer_right: bool) -> Pane:
        if self.is_leaf:
            return self
        child = self.right if prefer_right else self.left
        return child._nearest_leaf(prefer_right)
