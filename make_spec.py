from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

wb = Workbook()

# ── helpers ────────────────────────────────────────────────────────────────
def bdr():
    s = Side(style="thin", color="BBBBBB")
    return Border(left=s, right=s, top=s, bottom=s)
def fill(h): return PatternFill("solid", start_color=h, fgColor=h)
def fnt(bold=False, color="222222", size=10):
    return Font(bold=bold, color=color, size=size, name="Arial")
def aln(h="left", wrap=True):
    return Alignment(horizontal=h, vertical="center", wrap_text=wrap)

def title_row(ws, text, ncols=6):
    ws.merge_cells(f"A1:{get_column_letter(ncols)}1")
    c = ws["A1"]
    c.value = text
    c.font  = fnt(bold=True, size=13, color="FFFFFF")
    c.fill  = fill("1E2D3D")
    c.alignment = aln(h="center")
    ws.row_dimensions[1].height = 30

def section(ws, row, text, color="2D4A6A", ncols=6):
    ws.merge_cells(f"A{row}:{get_column_letter(ncols)}{row}")
    c = ws.cell(row, 1, text)
    c.font = fnt(bold=True, color="FFFFFF", size=10)
    c.fill = fill(color)
    c.alignment = aln(h="left")
    ws.row_dimensions[row].height = 20

def hdr(ws, row, headers, bg="4A6080"):
    for col, h in enumerate(headers, 1):
        c = ws.cell(row, col, h)
        c.font = fnt(bold=True, color="FFFFFF", size=9)
        c.fill = fill(bg)
        c.alignment = aln(h="center", wrap=False)
        c.border = bdr()
    ws.row_dimensions[row].height = 18

def wrow(ws, row, vals, bg="FFFFFF", h=22):
    for col, v in enumerate(vals, 1):
        c = ws.cell(row, col, v)
        c.fill = fill(bg)
        c.border = bdr()
        c.font = fnt(size=9)
        c.alignment = aln(h="left")
    ws.row_dimensions[row].height = h

# ══════════════════════════════════════════════════════════════════════════
# Sheet 1: キャラスプライト
# ══════════════════════════════════════════════════════════════════════════
ws1 = wb.active
ws1.title = "キャラスプライト"
for col, w in zip("ABCDEF", [24,16,16,16,12,34]):
    ws1.column_dimensions[col].width = w
title_row(ws1, "PixelAgents -- キャラクタースプライト仕様")

section(ws1, 2, "■ スプライトシート 基本規格（全キャラ共通）")
hdr(ws1, 3, ["項目","値","詳細","","",""])
specs = [
    ("シートサイズ",       "1376 x 768 px",   "PNG形式。8列x3行の合計24コマ","","",""),
    ("1セルサイズ",        "172 x 256 px",    "172x8=1376、256x3=768","","",""),
    ("ゲーム内表示サイズ", "75 x 112 px",     "コードで0.44倍に自動縮小","","",""),
    ("背景色",             "グレー単色でも可", "#EEEEEA付近。コードが自動で透過処理","","",""),
    ("推奨フォーマット",   "RGBA透過PNG",     "あらかじめ透過済みだとより品質UP","","",""),
    ("キャラの足位置",     "セル下端に揃える", "足がセル底辺に来るよう配置すること","","",""),
]
alt = ["F5F8FF","EBF0FA"]
for i, row in enumerate(specs, 4):
    wrow(ws1, i, row, alt[i%2], 20)
ws1.merge_cells(f"C4:F{3+len(specs)}")

r = 4 + len(specs) + 1
section(ws1, r, "■ 行・列ポーズ配置（現キャラ準拠 / 新キャラも同配置で作成）", "2D6A4A")
r += 1
hdr(ws1, r, ["行","列0","列1","列2","列3-5","列6-7"], "4A7A60")
r += 1
poses = [
    ("行0 (前面)", "歩き 左足前", "待機（正面立ち）", "腕組み/考え中", "各種正面ポーズ", "特殊ポーズ"),
    ("行1 (背面)", "歩き（背面）", "待機（後ろ立ち）", "後ろ姿バリエ", "--", "--"),
    ("行2 (側面)", "歩き 右足前", "待機（横立ち）", "歩き中間フレーム", "側面バリエ", "--"),
]
for i, row in enumerate(poses, r):
    wrow(ws1, i, row, ["E8F5EE","D8EDE0"][i%2], 24)

r += len(poses) + 1
section(ws1, r, "■ キャラクター一覧（最大8体）", "6A4A2D")
r += 1
hdr(ws1, r, ["No.", "ID", "名前", "状態", "スプライトパス", "備考"], "7A6040")
r += 1
chars = [
    ("1","char_gray","Yuki（グレー髪）","実装済","assets/sprites/char_gray/sheet.png","ヘッドフォン、黄色ジャケット"),
    ("2","char_pink","Hana（ピンク髪）","実装済","assets/sprites/char_pink/sheet.png","ブレザー、ピクセルアート調"),
    ("3","char_3","（未定）","未入手","assets/sprites/char_3/sheet.png",""),
    ("4","char_4","（未定）","未入手","assets/sprites/char_4/sheet.png",""),
    ("5","char_5","（未定）","未入手","assets/sprites/char_5/sheet.png",""),
    ("6","char_6","（未定）","未入手","assets/sprites/char_6/sheet.png",""),
    ("7","char_7","（未定）","未入手","assets/sprites/char_7/sheet.png",""),
    ("8","char_8","（未定）","未入手","assets/sprites/char_8/sheet.png",""),
]
for i, row in enumerate(chars, r):
    bg = "E8F0FF" if row[3] == "実装済" else ["FFFAF0","FFF3E0"][i%2]
    wrow(ws1, i, row, bg, 22)

# ══════════════════════════════════════════════════════════════════════════
# Sheet 2: 家具・背景
# ══════════════════════════════════════════════════════════════════════════
ws2 = wb.create_sheet("家具・背景")
for col, w in zip("ABCDEF", [22,14,14,16,10,32]):
    ws2.column_dimensions[col].width = w
title_row(ws2, "PixelAgents -- 家具・背景タイルセット仕様")

section(ws2, 2, "■ タイルセット 基本規格")
hdr(ws2, 3, ["項目","値","詳細","","",""])
tile_specs = [
    ("基本タイルサイズ",   "64 x 64 px",    "全家具・床・壁はこの倍数で作成","","",""),
    ("ゲームウィンドウ",   "900 x 520 px",  "タイル換算: 約14x8タイル","","",""),
    ("壁エリア高さ",       "228 px（上44%）","y=0~228が壁。家具の背面はここ","","",""),
    ("床エリア高さ",       "292 px（下56%）","y=228~520が床。キャラが歩く","","",""),
    ("歩行可能範囲",       "x=70~830, y=288~490","この範囲にキャラが収まる","","",""),
    ("フォーマット",       "RGBA透過PNG",   "背景を透過しておくこと","","",""),
]
for i, row in enumerate(tile_specs, 4):
    wrow(ws2, i, row, ["F5F8FF","EBF0FA"][i%2], 20)
ws2.merge_cells(f"C4:F{3+len(tile_specs)}")

r2 = 4 + len(tile_specs) + 1
section(ws2, r2, "■ 家具・オブジェクト 素材リスト", "2D6A4A")
r2 += 1
hdr(ws2, r2, ["素材名", "素材サイズ(px)", "タイル換算", "ゲーム表示サイズ", "優先度", "備考"], "4A7A60")
r2 += 1
furniture = [
    ("デスク天板",      "128 x 64",  "2x1",    "88 x 38 px",  "高", "コード描画を置き換え / 3台配置"),
    ("モニター",        "64 x 80",   "1x1.25", "36 x 25 px",  "高", "デスクの上に配置"),
    ("キーボード",      "64 x 32",   "1x0.5",  "44 x 10 px",  "高", "デスクの手前"),
    ("椅子",            "64 x 64",   "1x1",    "40 x 40 px",  "中", "デスク手前（キャラの下に描画）"),
    ("本棚",            "128 x 128", "2x2",    "80 x 80 px",  "中", "壁沿いに配置"),
    ("観葉植物",        "64 x 96",   "1x1.5",  "50 x 75 px",  "中", "コーナー装飾"),
    ("コーヒーメーカー","64 x 80",   "1x1.25", "45 x 56 px",  "低", "キッチンエリア想定"),
    ("ホワイトボード",  "128 x 128", "2x2",    "90 x 90 px",  "低", "壁に掛ける"),
    ("ゴミ箱",          "32 x 48",   "0.5x0.75","25 x 38 px", "低", "各デスク横"),
    ("床タイル（基本）","64 x 64",   "1x1",    "64 x 64 px",  "中", "フローリング / カーペット等"),
    ("床タイル（暗め）","64 x 64",   "1x1",    "64 x 64 px",  "中", "市松模様用の差し色"),
    ("壁タイル",        "64 x 64",   "1x1",    "64 x 64 px",  "低", "壁面テクスチャ"),
    ("巾木（壁下部）",  "900 x 16",  "14x0.25","900 x 8 px",  "低", "壁と床の境界ライン"),
]
for i, row in enumerate(furniture, r2):
    bg = ("E8EEFF" if row[4]=="高" else "FFFCE8" if row[4]=="中" else ["F0FFF4","E0F5E8"][i%2])
    wrow(ws2, i, row, bg, 22)

# ══════════════════════════════════════════════════════════════════════════
# Sheet 3: UIアイコン
# ══════════════════════════════════════════════════════════════════════════
ws3 = wb.create_sheet("UIアイコン")
for col, w in zip("ABCDEF", [22,18,16,20,10,28]):
    ws3.column_dimensions[col].width = w
title_row(ws3, "PixelAgents -- UIアイコン仕様")

section(ws3, 2, "■ 状態ドットアイコン（現在はコード描画の円 / 将来PNG差し替え可）")
hdr(ws3, 3, ["状態", "現在の色(RGB)", "推奨サイズ", "ファイル名", "優先度", "意味"])
dots = [
    ("idle / 待機",    "RGB(100,210,100) 緑", "24 x 24 px", "icon_idle.png",    "低", "ランダム歩き回り中"),
    ("walk / 移動",    "RGB(100,160,255) 青", "24 x 24 px", "icon_walk.png",    "低", "目的地へ移動中"),
    ("work / 作業",    "RGB(255,200, 50) 黄", "24 x 24 px", "icon_work.png",    "低", "ツール実行中"),
    ("wait / 待機",    "RGB(230,220, 80) 黄緑","24 x 24 px","icon_wait.png",    "低", "ユーザー入力待ち"),
    ("blocked / 停止", "RGB(255, 70, 70) 赤", "24 x 24 px", "icon_blocked.png", "低", "エラー・ブロック"),
    ("done / 完了",    "（未実装）",           "24 x 24 px", "icon_done.png",    "中", "タスク完了（将来実装）"),
]
for i, row in enumerate(dots, 4):
    wrow(ws3, i, row, ["F5F5FF","EBEBFF"][i%2], 22)

section(ws3, 11, "■ スピーチバブルアイコン（現在はテキスト描画）", "2D6A4A")
hdr(ws3, 12, ["用途", "現在の表示", "推奨サイズ", "ファイル名", "優先度", "備考"], "4A7A60")
bubbles = [
    ("work / 作業中",    "テキスト ...", "32 x 24 px", "bubble_work.png",    "低", "省略記号"),
    ("wait / 待ち",      "テキスト ?",  "32 x 24 px", "bubble_wait.png",    "低", "疑問符"),
    ("blocked / エラー", "テキスト !",  "32 x 24 px", "bubble_blocked.png", "低", "感嘆符"),
    ("done / 完了",      "（未実装）",  "32 x 24 px", "bubble_done.png",    "中", "チェックマーク"),
    ("think / 考え中",   "（未実装）",  "32 x 24 px", "bubble_think.png",   "低", "雲形バブル"),
]
for i, row in enumerate(bubbles, 13):
    wrow(ws3, i, row, ["F0FFF4","E0F5E8"][i%2], 22)

# ══════════════════════════════════════════════════════════════════════════
# Sheet 4: サイズ関係図
# ══════════════════════════════════════════════════════════════════════════
ws4 = wb.create_sheet("サイズ関係図")
ws4.column_dimensions["A"].width = 80
title_row(ws4, "PixelAgents -- 画面レイアウト・サイズ関係図", 1)

diagram = [
    "",
    "[ ゲームウィンドウ全体: 900 x 520 px ]",
    "+-------------------------------------------------------------------+",
    "|  壁エリア  高さ228px  (上44%)                                     |",
    "|  +----------+    +----------+    +----------+                    |",
    "|  | モニター  |    | モニター  |    | モニター  |  素材: 64x80 px   |",
    "|  | 36x25 px  |    | 36x25 px  |    | 36x25 px  |  (表示サイズ)    |",
    "|  +----------+    +----------+    +----------+                    |",
    "|  |  デスク   |    |  デスク   |    |  デスク   |  素材: 128x64 px |",
    "|  |  88x38 px |    |  88x38 px |    |  88x38 px |  (表示サイズ)    |",
    "|  +----------+    +----------+    +----------+                    |",
    "+--------------------------- y=228 --------------------------------+",
    "|  床エリア  高さ292px  (下56%)   歩行範囲: x=70~830, y=288~490    |",
    "|                                                                   |",
    "|        [Yuki]                         [Hana]                     |",
    "|        75x112 px                      75x112 px                  |",
    "|        (原寸172x256の0.44倍)                                      |",
    "|                                                                   |",
    "+-------------------------------------------------------------------+",
    "",
    "[ スプライトシート: 1376 x 768 px  /  8列 x 3行  /  各セル172x256 px ]",
    "+------+------+------+------+------+------+------+------+",
    "| C0   | C1   | C2   | C3   | C4   | C5   | C6   | C7   |",
    "|歩き1 |待機  |腕組み|ポーズ|ポーズ|集中  |ポーズ|ポーズ|  行0: 前面",
    "+------+------+------+------+------+------+------+------+",
    "|歩き3 |後ろ  |後ろ2 |後ろ3 |後ろ4 |後ろ5 |後ろ6 |後ろ7 |  行1: 背面",
    "+------+------+------+------+------+------+------+------+",
    "|歩き2 |横立ち|横2   |横3   |横4   |横5   |横6   |横7   |  行2: 側面",
    "+------+------+------+------+------+------+------+------+",
    "  ^walk  ^idle  ^wait                  ^work",
    "",
    "[ 歩きアニメ フレーム構成 ]",
    "  現在 : 行0C0 -> 行2C0  (2フレーム / 7fps)",
    "  推奨 : 行0C0 -> 行2C2 -> 行0C0 -> 行2C2  (4フレームで滑らか)",
    "  最良 : 行2 の C0,C2,C4,C6 を歩きフレームとして使用 (4フレーム)",
    "",
    "[ 画像AIへの指示テンプレート ]",
    "  - 解像度: 1376x768 px、8列x3行グリッド",
    "  - 1キャラ1セル (172x256 px)",
    "  - 行0=正面、行1=背面、行2=側面(左向き)",
    "  - 各行の列0は歩きポーズ(左足前 or 右足前)",
    "  - 各行の列1は待機立ちポーズ",
    "  - 背景は均一なグレー(#EEEEEA)、またはRGBA透過",
    "  - 足がセル下端に来るよう配置",
    "  - チビキャラ(頭身2~3)またはピクセルアート調",
]

for i, line in enumerate(diagram, 2):
    c = ws4.cell(i+1, 1, line)
    c.font = Font(name="Consolas", size=9, color="222222")
    ws4.row_dimensions[i+1].height = 14

path = r"C:\dev\PixelAgents\PixelAgentsCustom\画像仕様書.xlsx"
wb.save(path)
print(f"saved: {path}")
