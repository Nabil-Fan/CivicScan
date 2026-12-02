"""Generate a clean, modern, no-boxes PowerPoint presentation for CivicScan."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = Path(__file__).resolve().parent / "figures"
OUT_PPTX = Path(__file__).resolve().parent / "CivicScan_Presentasi.pptx"
PREVIEW_DIR = Path("/tmp/pptx_slides_preview")

# Modern Editorial Palette (No AI Purple/Neon, No Corporate Boxes)
OBSIDIAN = RGBColor(0x12, 0x14, 0x17)
PAPER = RGBColor(0xFA, 0xF9, 0xF6)
INK = RGBColor(0x16, 0x18, 0x1C)
LIGHT_INK = RGBColor(0xF5, 0xF4, 0xF0)
STONE = RGBColor(0x6A, 0x6E, 0x75)
LIGHT_STONE = RGBColor(0xA6, 0xAA, 0xB2)
TERRACOTTA = RGBColor(0xC8, 0x4B, 0x28)
COVER_ACCENT = RGBColor(0xD9, 0x5D, 0x39)
PINE = RGBColor(0x1D, 0x63, 0x54)
HAIRLINE = RGBColor(0xDD, 0xDA, 0xD3)
DARK_HAIRLINE = RGBColor(0x2C, 0x30, 0x36)

FONT_BODY = "Avenir Next"
FONT_HEAD = "Avenir Next Demi Bold"

SLIDE_W = 13.333
SLIDE_H = 7.5

# Preview canvas resolution (120 px / inch -> 1600x900)
PX_PER_IN = 120
AVENIR_TTC = "/System/Library/Fonts/Avenir Next.ttc"


def rgb_tuple(c: RGBColor) -> tuple[int, int, int]:
    return (c[0], c[1], c[2])


class SlideCanvas:
    """Writes simultaneously to python-pptx Slide and a 1:1 PIL preview image."""

    def __init__(self, pptx_slide, bg: RGBColor, index: int, total: int, preview_list: list[tuple[int, Image.Image]]):
        self.slide = pptx_slide
        self.bg = bg
        self.index = index
        self.total = total

        fill = pptx_slide.background.fill
        fill.solid()
        fill.fore_color.rgb = bg

        img = Image.new("RGB", (int(round(SLIDE_W * PX_PER_IN)), int(round(SLIDE_H * PX_PER_IN))), rgb_tuple(bg))
        self.img = img
        self.draw = ImageDraw.Draw(img)
        preview_list.append((index, img))

    def _font(self, size_pt: float, bold: bool = False) -> ImageFont.FreeTypeFont:
        px = int(round(size_pt * (PX_PER_IN / 72.0)))
        idx = 2 if bold else 7  # 2 = Demi Bold, 7 = Regular in Avenir Next.ttc
        try:
            return ImageFont.truetype(AVENIR_TTC, px, index=idx)
        except OSError:
            return ImageFont.load_default()

    def line(self, x: float, y: float, w: float, h: float, color: RGBColor) -> None:
        shp = self.slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shp.fill.solid()
        shp.fill.fore_color.rgb = color
        shp.line.fill.background()
        shp.shadow.inherit = False

        x0 = int(round(x * PX_PER_IN))
        y0 = int(round(y * PX_PER_IN))
        x1 = max(x0 + 1, int(round((x + w) * PX_PER_IN)))
        y1 = max(y0 + 1, int(round((y + h) * PX_PER_IN)))
        self.draw.rectangle([x0, y0, x1, y1], fill=rgb_tuple(color))

    def _wrap_lines(self, text: str, font: ImageFont.FreeTypeFont, max_w_px: int) -> list[str]:
        out: list[str] = []
        for para in text.split("\n"):
            if not para.strip():
                out.append("")
                continue
            words = para.split(" ")
            cur = ""
            for w in words:
                cand = f"{cur} {w}".strip()
                bbox = self.draw.textbbox((0, 0), cand, font=font)
                if bbox[2] - bbox[0] <= max_w_px or not cur:
                    cur = cand
                else:
                    out.append(cur)
                    cur = w
            if cur:
                out.append(cur)
        return out

    def text(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        content: str,
        *,
        size: float = 14.0,
        bold: bool = False,
        color: RGBColor = INK,
        align: PP_ALIGN = PP_ALIGN.LEFT,
        line_spacing: float = 1.22,
    ) -> None:
        tb = self.slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = Inches(0.0)
        tf.margin_right = Inches(0.0)
        tf.margin_top = Inches(0.0)
        tf.margin_bottom = Inches(0.0)

        paras = content.split("\n")
        for idx, line in enumerate(paras):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = line_spacing
            if idx < len(paras) - 1:
                p.space_after = Pt(4)
            run = p.add_run()
            run.text = line
            run.font.name = FONT_HEAD if bold else FONT_BODY
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.color.rgb = color

        # Mirror accurately onto preview PNG and assert text stays within allocated height
        fnt = self._font(size, bold=bold)
        max_w_px = int(round(w * PX_PER_IN))
        max_h_px = int(round(h * PX_PER_IN))
        x_px = int(round(x * PX_PER_IN))
        y_px = int(round(y * PX_PER_IN))
        line_h_px = int(round(size * (PX_PER_IN / 72.0) * line_spacing))

        cur_y = y_px
        for p_idx, para in enumerate(paras):
            wrapped = self._wrap_lines(para, fnt, max_w_px)
            for wl in wrapped:
                bbox = self.draw.textbbox((0, 0), wl, font=fnt)
                tw = bbox[2] - bbox[0]
                if align == PP_ALIGN.RIGHT:
                    tx = x_px + max_w_px - tw
                elif align == PP_ALIGN.CENTER:
                    tx = x_px + (max_w_px - tw) // 2
                else:
                    tx = x_px
                self.draw.text((tx, cur_y), wl, font=fnt, fill=rgb_tuple(color))
                cur_y += line_h_px
            if p_idx < len(paras) - 1:
                cur_y += int(round(4 * (PX_PER_IN / 72.0)))

        used_h = (cur_y - y_px) / PX_PER_IN
        if used_h > h + 0.12:
            raise AssertionError(f"Slide {self.index:02d} text overflow ({used_h:.2f}\" > {h:.2f}\"): {content[:60]!r}")

    def image(self, img_path: Path, x: float, y: float, max_w: float, max_h: float) -> None:
        with Image.open(img_path) as im:
            iw, ih = im.size
        ratio = iw / ih
        if max_w / max_h > ratio:
            draw_h = max_h
            draw_w = max_h * ratio
        else:
            draw_w = max_w
            draw_h = max_w / ratio
        off_x = x + (max_w - draw_w) / 2.0
        off_y = y + (max_h - draw_h) / 2.0

        self.slide.shapes.add_picture(str(img_path), Inches(off_x), Inches(off_y), width=Inches(draw_w), height=Inches(draw_h))

        with Image.open(img_path) as src:
            resized = src.convert("RGB").resize((int(round(draw_w * PX_PER_IN)), int(round(draw_h * PX_PER_IN))), Image.Resampling.LANCZOS)
            self.img.paste(resized, (int(round(off_x * PX_PER_IN)), int(round(off_y * PX_PER_IN))))

    def header(self, kicker: str, headline: str, notes: str) -> None:
        self.text(0.80, 0.44, 9.5, 0.25, kicker.upper(), size=10.5, bold=True, color=TERRACOTTA)
        self.text(0.80, 0.72, 11.73, 0.96, headline, size=24.0, bold=True, color=INK, line_spacing=1.12)
        self.line(0.80, 1.80, 11.73, 0.012, HAIRLINE)

        self.line(0.80, 6.96, 11.73, 0.010, HAIRLINE)
        self.text(0.80, 7.06, 8.8, 0.25, "CivicScan  /  Pemodelan Wilayah Pendidikan Tinggi AS", size=10.0, color=STONE)
        self.text(11.0, 7.06, 1.53, 0.25, f"{self.index:02d} / {self.total:02d}", size=10.0, bold=True, color=INK, align=PP_ALIGN.RIGHT)
        self.slide.notes_slide.notes_text_frame.text = notes


def main() -> None:
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)
    blank = prs.slide_layouts[6]
    total = 10
    previews: list[tuple[int, Image.Image]] = []

    def new_slide(idx: int, bg: RGBColor = PAPER) -> SlideCanvas:
        return SlideCanvas(prs.slides.add_slide(blank), bg, idx, total, previews)

    # ------------------------------------------------------------------
    # SLIDE 1: PEMBUKA MODERN (Dark Obsidian, Tanpa Logo Kampus, No Boxes)
    # ------------------------------------------------------------------
    s1 = new_slide(1, OBSIDIAN)
    s1.line(0.85, 0.85, 0.95, 0.045, COVER_ACCENT)
    s1.text(0.85, 1.05, 9.0, 0.28, "CIVICSCAN  /  PEMBARUAN MODEL & ANALISIS WILAYAH", size=11.0, bold=True, color=COVER_ACCENT)
    s1.text(
        0.85,
        1.52,
        11.2,
        2.30,
        "Mengapa satu rumus nasional selalu meleset menebak kondisi lokal.",
        size=42.0,
        bold=True,
        color=LIGHT_INK,
        line_spacing=1.08,
    )
    s1.text(
        0.85,
        3.95,
        9.4,
        0.95,
        "Perjalanan pembaruan sistem dari prototipe sempit menjadi model wilayah mandiri pada 3.097 kabupaten Amerika Serikat, lengkap dengan uji ketahanan dan tampilan web baru.",
        size=16.5,
        color=LIGHT_STONE,
        line_spacing=1.35,
    )
    s1.line(0.85, 5.42, 11.63, 0.012, DARK_HAIRLINE)

    s1.text(0.85, 5.65, 7.6, 0.26, "TIM PENYUSUN", size=10.0, bold=True, color=COVER_ACCENT)
    s1.text(
        0.85,
        5.94,
        8.4,
        1.05,
        "Zendinan Okbah Hasan (L0124126)  •  Mufti Faris Murtadho (L0124133)\nMuhamad Nabil Fannani (L0124135)  •  Rafy Dhia Najmi Ilham (L0124140)  •  Revan Alifian Zhafran (L0124154)",
        size=11.0,
        color=LIGHT_INK,
        line_spacing=1.55,
    )
    s1.text(9.35, 5.68, 3.1, 0.26, "DOSEN PENGAMPU", size=10.0, bold=True, color=COVER_ACCENT)
    s1.text(
        9.35,
        5.96,
        3.2,
        0.85,
        "Dr. Shaifudin Zuhdi, M.Kom., M.Cs.\nInformatika • 2026",
        size=12.0,
        color=LIGHT_INK,
        line_spacing=1.42,
    )
    s1.slide.notes_slide.notes_text_frame.text = (
        "Pembuka: hari ini kami membahas perjalanan pembaruan CivicScan, kenapa model lama diubah, apa saja yang diperbarui kemarin, dan hasilnya."
    )

    # ------------------------------------------------------------------
    # SLIDE 2: TITIK AWAL — KENAPA VERSI KEMARIN HARUS DIUBAH?
    # ------------------------------------------------------------------
    s2 = new_slide(2)
    s2.header(
        "01  /  Titik Awal Masalah",
        "Versi kemarin masih terlalu sempit, memakai indikator yang membingungkan, dan belum tahan uji.",
        "Jelaskan kondisi sebelum pembaruan kemarin: data kecil 159 kabupaten Georgia (plus sisa dataset Chicago), indikator kesenjangan Gini kebalik arah, dan UI yang sulit dibaca awam.",
    )
    s2.text(0.80, 2.25, 4.1, 0.95, "159 -> 3.097", size=48.0, bold=True, color=TERRACOTTA, line_spacing=1.0)
    s2.text(
        0.80,
        3.25,
        3.9,
        1.10,
        "Kabupaten yang kini dianalisis. Melompat dari uji coba satu negara bagian (Georgia) menjadi hampir seluruh daratan Amerika Serikat.",
        size=14.0,
        color=STONE,
        line_spacing=1.35,
    )
    s2.text(
        0.80,
        4.65,
        3.9,
        1.45,
        "Sebelumnya, hasil sistem mudah memicu salah paham saat dibaca orang awam maupun saat diuji ulang secara ilmiah.",
        size=13.5,
        color=INK,
        line_spacing=1.35,
    )

    s2.line(5.05, 2.20, 0.012, 4.30, HAIRLINE)

    items2 = [
        ("Data lama sempit dan tercampur", "Masih memakai tolok ukur lama 159 kabupaten Georgia, sempat terselip dataset lain (Chicago), dan memakai indeks ketimpangan (Gini) yang arah pengaruhnya terbalik di kota besar."),
        ("Hitungan bergantung paket luar", "Mesin hitung masih meminjam pustaka siap pakai sehingga alurnya tertutup dan terasa berat ketika jumlah wilayah melonjak nyaris 20 kali lipat."),
        ("Tampilan hasil membingungkan", "Arah selisih error antarhalaman di web sempat tidak seragam dan bahasanya masih terlalu penuh istilah teknis tanpa penjelasan nyata."),
    ]
    for i, (head, body) in enumerate(items2):
        yy = 2.22 + i * 1.48
        s2.text(5.45, yy, 7.05, 0.34, head, size=16.5, bold=True, color=INK)
        s2.text(5.45, yy + 0.36, 7.05, 0.92, body, size=13.5, color=STONE, line_spacing=1.32)
        if i < 2:
            s2.line(5.45, yy + 1.32, 7.05, 0.010, HAIRLINE)

    # ------------------------------------------------------------------
    # SLIDE 3: APA SAJA YANG DI-UPDATE KEMARIN?
    # ------------------------------------------------------------------
    s3 = new_slide(3)
    s3.header(
        "02  /  Pembaruan Kemarin",
        "Empat perbaikan utama membenahi data, mesin hitung, uji validasi, sekaligus tampilan web.",
        "Paparkan konkret apa saja yang di-update kemarin di repo CivicScan, dari pembersihan dataset sampai antarmuka web baru.",
    )
    updates = [
        ("01", "Rapikan & Luaskan Data", "Hapus sisa data Chicago, gabung data sensus resmi 2022–2023 menjadi 3.097 kabupaten bersih, buang 3 wilayah mikro di Texas (< 200 dewasa), dan ganti indeks Gini dengan tingkat pengangguran."),
        ("02", "Tulis Mesin Mandiri", "Seluruh aljabar matriks regresi ditulis ulang memakai NumPy dan Pandas murni tanpa pustaka hitam-kotak. Kalibrasi penuh seluruh AS selesai dalam sekitar 1 detik."),
        ("03", "Pasang Uji Ketahanan", "Menambah uji blok geografis terpisah agar model tidak sekadar menghafal tetangga, mengecek kestabilan matriks lokal, dan menguji ulang memakai kode desa resmi mentah."),
        ("04", "Buat Web Mudah Dipahami", "Menyeragamkan arah tanda selisih prediksi, membuat warna peta simetris, menambahkan simulasi 'bagaimana jika' saat klik kabupaten, serta menyinkronkan 22 paper acuan."),
    ]
    col_w = 2.68
    gap_w = 0.33
    for i, (num, title_u, desc_u) in enumerate(updates):
        cx = 0.80 + i * (col_w + gap_w)
        s3.text(cx, 2.22, col_w, 0.65, num, size=34.0, bold=True, color=TERRACOTTA if i % 2 == 0 else PINE)
        s3.line(cx, 2.95, col_w, 0.025, INK if i % 2 == 0 else PINE)
        s3.text(cx, 3.16, col_w, 0.65, title_u, size=16.0, bold=True, color=INK, line_spacing=1.18)
        s3.text(cx, 3.88, col_w, 2.65, desc_u, size=13.0, color=STONE, line_spacing=1.38)

    # ------------------------------------------------------------------
    # SLIDE 4: RESEARCH GAP — APA YANG BELUM DIJAWAB STUDI LAMA?
    # ------------------------------------------------------------------
    s4 = new_slide(4)
    s4.header(
        "03  /  Celah Riset Sebelumnya",
        "Penelitian klasik hanya menguji satu negara bagian dan belum membuktikan ketahanan model.",
        "Jelaskan research gap studi benchmark Georgia (Fotheringham 2002) & literatur lama: belum diuji nasional, belum pakai blok wilayah terpisah, dan belum cek kolinearitas lokal.",
    )
    gaps = [
        ("Skala Terlalu Lokal", "Tolok ukur klasik Fotheringham (2002) hanya memotret 159 kabupaten Georgia tahun 1990, sehingga belum membuktikan polanya lintas ekonomi satu negara.", "Diubah: diuji pada 3.097 kabupaten di 48 wilayah daratan AS."),
        ("Belum Uji Wilayah Terpisah", "Banyak studi hanya melapor pada data latih. Tanpa pengujian blok wilayah yang disisihkan, model rentan dikritik sekadar meniru tetangga di sebelahnya.", "Diubah: ditambah validasi silang 5 blok wilayah terpisah."),
        ("Rawan Bias & Kolom Bertabrakan", "Indikator ketimpangan (Gini) memicu hubungan terbalik, sementara jendela radius kecil berisiko membuat dua faktor saling bertabrakan dalam hitungan lokal.", "Diubah: diganti pengangguran serta dicek stabilitas matriks di semua titik."),
    ]
    for i, (gtitle, gbody, gfix) in enumerate(gaps):
        gy = 2.15 + i * 1.56
        s4.text(0.80, gy, 3.55, 0.58, gtitle, size=18.0, bold=True, color=INK, line_spacing=1.15)
        s4.text(4.65, gy, 7.88, 0.72, gbody, size=13.2, color=STONE, line_spacing=1.30)
        s4.text(4.65, gy + 0.78, 7.88, 0.38, gfix, size=13.0, bold=True, color=PINE)
        if i < 2:
            s4.line(0.80, gy + 1.34, 11.73, 0.010, HAIRLINE)

    # ------------------------------------------------------------------
    # SLIDE 5: CARA KERJA MODEL DENGAN ANALOGI SEDERHANA
    # ------------------------------------------------------------------
    s5 = new_slide(5)
    s5.header(
        "04  /  Cara Kerja yang Masuk Akal",
        "Bayangkan satu termometer nasional melawan jaringan sensor cuaca di tiap distrik.",
        "Gunakan analogi yang sama seperti di halaman Cara Kerja web CivicScan agar dosen dan awam langsung menangkap inti matematika tanpa dibombardir rumus.",
    )
    s5.text(0.80, 2.02, 5.5, 0.34, "Model Biasa (Satu Rumus Global)", size=16.5, bold=True, color=TERRACOTTA)
    s5.text(
        0.80,
        2.40,
        5.5,
        1.15,
        "Memakai satu garis rata-rata untuk seluruh negeri. Kenaikan 1% kemiskinan dianggap menurunkan lulusan sarjana dengan porsi identik di New York, pegunungan Colorado, maupun pelosok Dakota.",
        size=13.0,
        color=STONE,
        line_spacing=1.32,
    )
    s5.line(6.65, 2.02, 0.012, 1.45, HAIRLINE)
    s5.text(7.00, 2.02, 5.5, 0.34, "Model Lokal (Berbasis Wilayah)", size=16.5, bold=True, color=PINE)
    s5.text(
        7.00,
        2.40,
        5.5,
        1.15,
        "Menghitung rumus tersendiri untuk tiap kabupaten dengan membaca 127 tetangga terdekatnya. Tetangga dekat diberi pengaruh kuat; semakin jauh jaraknya, bobot mengecil halus hingga nol.",
        size=13.0,
        color=STONE,
        line_spacing=1.32,
    )
    s5.image(FIG_DIR / "slide_kernel_clean.png", 0.90, 3.65, 11.53, 3.15)

    # ------------------------------------------------------------------
    # SLIDE 6: HASIL UTAMA DI PETA & TIGA ANGKA KUNCI
    # ------------------------------------------------------------------
    s6 = new_slide(6)
    s6.header(
        "05  /  Hasil Pertama di Peta",
        "Kemampuan menjelaskan variasi lulusan sarjana naik 73%, dan gumpalan bias di peta mereda.",
        "Ajak audiens membandingkan kedua peta: merah pekat dan biru pekat yang menggumpal pada Model Biasa jauh lebih tenang pada Model Lokal.",
    )
    s6.image(FIG_DIR / "slide_map_clean.png", 0.70, 1.92, 11.93, 3.65)
    s6.line(0.80, 5.66, 11.73, 0.010, HAIRLINE)

    kpis = [
        ("33% -> 57%", "Pola pendidikan yang berhasil dijelaskan model (naik 73% secara relatif)", PINE),
        ("-78%", "Penurunan gumpalan error antarwilayah pada peta (Moran's I: 0,31 ke 0,07)", PINE),
        ("~1 detik", "Waktu hitung penuh 3.097 kabupaten memakai aljabar matriks mandiri", INK),
    ]
    for i, (val, desc_k, col_k) in enumerate(kpis):
        kx = 0.80 + i * 4.02
        s6.text(kx, 5.78, 3.7, 0.56, val, size=30.0, bold=True, color=col_k)
        s6.text(kx, 6.38, 3.7, 0.52, desc_k, size=11.5, color=STONE, line_spacing=1.22)

    # ------------------------------------------------------------------
    # SLIDE 7: BUKTI NYATA — TIDAK ADA LAGI TEBAKAN MINUS
    # ------------------------------------------------------------------
    s7 = new_slide(7)
    s7.header(
        "06  /  Bukti di Lapangan",
        "Model biasa menebak persentase sarjana negatif di wilayah termiskin; model lokal memulihkannya.",
        "Soroti 6 kabupaten SD & ND yang ditebak minus hingga -7.5% oleh Model Biasa, dan jelaskan win-rate 61.1% vs 31.9% apa adanya.",
    )
    s7.image(FIG_DIR / "slide_negative_fix.png", 0.65, 2.02, 7.65, 4.72)

    s7.line(8.55, 2.15, 0.012, 4.45, HAIRLINE)
    s7.text(8.90, 2.18, 3.6, 0.72, "61,1%", size=46.0, bold=True, color=PINE)
    s7.text(
        8.90,
        2.98,
        3.6,
        1.10,
        "Dari 3.097 kabupaten (1.891 wilayah) lebih tepat ditebak oleh Model Lokal.",
        size=13.5,
        color=INK,
        line_spacing=1.32,
    )
    s7.line(8.90, 4.22, 3.6, 0.010, HAIRLINE)
    s7.text(
        8.90,
        4.42,
        3.6,
        2.20,
        "Sementara di 988 wilayah lain (31,9%) model biasa sedikit lebih dekat, dan 218 wilayah nyaris imbang.\n\nYang paling krusial: seluruh 6 prediksi mustahil di bawah nol persen benar-benar hilang.",
        size=12.8,
        color=STONE,
        line_spacing=1.34,
    )

    # ------------------------------------------------------------------
    # SLIDE 8: MENGAPA TIAP DAERAH PUNYA PENGARUH BERBEDA?
    # ------------------------------------------------------------------
    s8 = new_slide(8)
    s8.header(
        "07  /  Membaca Karakter Wilayah",
        "Pengaruh kemiskinan dan pengangguran ternyata tidak seragam dari satu daerah ke daerah lain.",
        "Jelaskan kenapa di histogram lokal beberapa wilayah bisa berbalik positif (fenomena kota kampus) dan pastikan ke dosen bahwa kondisi matriks aman.",
    )
    s8.image(FIG_DIR / "slide_local_effects.png", 0.70, 2.00, 6.80, 4.78)

    s8.line(7.80, 2.15, 0.012, 4.45, HAIRLINE)
    s8.text(8.15, 2.18, 4.35, 0.56, "Mengapa beberapa wilayah berbalik positif?", size=16.0, bold=True, color=INK, line_spacing=1.18)
    s8.text(
        8.15,
        2.80,
        4.35,
        1.55,
        "Di kabupaten kota kampus, banyak mahasiswa berpenghasilan rendah tercatat masuk statistik miskin padahal lingkungan sekitarnya dipenuhi lulusan perguruan tinggi. Model lokal menangkap pola khas ini, sementara garis rata-rata nasional menyamaratakannya.",
        size=12.8,
        color=STONE,
        line_spacing=1.32,
    )
    s8.line(8.15, 4.52, 4.35, 0.010, HAIRLINE)
    s8.text(8.15, 4.72, 4.35, 0.42, "Aman dari hitungan tidak stabil", size=16.0, bold=True, color=PINE)
    s8.text(
        8.15,
        5.16,
        4.35,
        1.45,
        "Setiap jendela 127 tetangga sudah dicek kestabilan matriksnya (angka kondisi maksimal 28,9, di bawah batas waspada 30), sehingga arah koefisien bukan akibat error pembagian.",
        size=12.8,
        color=STONE,
        line_spacing=1.32,
    )

    # ------------------------------------------------------------------
    # SLIDE 9: UJI BLOK TERPISAH & PERTANYAAN PENGUJI
    # ------------------------------------------------------------------
    s9 = new_slide(9)
    s9.header(
        "08  /  Uji Ketahanan & Tanya-Jawab Kritis",
        "Saat diuji di wilayah yang belum pernah dilihat model, tebakan model lokal tetap lebih akurat.",
        "Bahas hasil 5-Fold Spatial Block CV (RMSE 8.43 -> 8.13) dan uji ganti kode desa resmi (RUCC), plus antisipasi dua pertanyaan paling sering muncul dari dosen.",
    )
    s9.image(FIG_DIR / "slide_cv_clean.png", 0.70, 2.05, 6.45, 4.35)
    s9.text(
        0.80,
        6.46,
        6.25,
        0.38,
        "Pengujian dilakukan dengan menyisihkan 5 blok wilayah penuh agar tidak ada kebocoran tetangga.",
        size=11.5,
        color=STONE,
    )

    s9.line(7.45, 2.10, 0.012, 4.60, HAIRLINE)
    s9.text(7.80, 2.15, 4.7, 0.56, "Kenapa metrik penalti kompleksitas (BIC) justru lebih tinggi?", size=15.0, bold=True, color=TERRACOTTA, line_spacing=1.18)
    s9.text(
        7.80,
        2.76,
        4.7,
        1.40,
        "Karena ukuran sampel besar (3.097 titik) membuat penalti BIC sangat berat bagi model berparameter lokal. Untuk menilai kecocokan geografis, standar riset memakai skor AIC terkoreksi dan uji blok terpisah.",
        size=12.8,
        color=STONE,
        line_spacing=1.32,
    )
    s9.line(7.80, 4.34, 4.7, 0.010, HAIRLINE)
    s9.text(7.80, 4.54, 4.7, 0.56, "Kenapa masih ada sedikit sisa gumpalan error di peta?", size=15.0, bold=True, color=INK, line_spacing=1.18)
    s9.text(
        7.80,
        5.15,
        4.7,
        1.45,
        "Meski sudah turun 78%, ada faktor luar ekonomi, seperti lokasi laboratorium riset besar (contoh: Los Alamos) dan pusat teknologi, yang memang tidak tercatat di data kemiskinan biasa.",
        size=12.8,
        color=STONE,
        line_spacing=1.32,
    )

    # ------------------------------------------------------------------
    # SLIDE 10: KESIMPULAN & KE MANA LANGKAH SELANJUTNYA
    # ------------------------------------------------------------------
    s10 = new_slide(10)
    s10.header(
        "09  /  Kesimpulan & Arah Lanjut",
        "CivicScan kini berdiri di atas data bersih, mesin hitung mandiri, dan bukti uji yang jelas.",
        "Rangkum perjalanan lengkap dari awal sampai rencana pengembangan berikutnya (radius terpisah per faktor & penerapan pada data kabupaten/kota BPS Indonesia).",
    )
    s10.text(0.80, 2.15, 5.4, 0.38, "Posisi Sekarang Setelah Pembaruan", size=18.0, bold=True, color=PINE)
    now_pts = [
        ("Berbasis bukti nasional", "Sebanyak 3.097 kabupaten bersih menggantikan sampel sempit Georgia dan membuang fitur yang bias."),
        ("Mandiri & terbuka diaudit", "Seluruh hitungan memakai matriks NumPy sendiri dengan waktu eksekusi sekitar 1 detik."),
        ("Terbukti lebih akurat", "Menang di 61,1% kabupaten, memulihkan seluruh tebakan negatif, dan tetap unggul saat diuji per blok wilayah."),
    ]
    for i, (lead, txt) in enumerate(now_pts):
        yy = 2.75 + i * 1.25
        s10.text(0.80, yy, 5.4, 0.30, lead, size=14.0, bold=True, color=INK)
        s10.text(0.80, yy + 0.32, 5.4, 0.78, txt, size=13.0, color=STONE, line_spacing=1.30)

    s10.line(6.65, 2.15, 0.012, 4.45, HAIRLINE)

    s10.text(7.05, 2.15, 5.4, 0.38, "Batasan & Rencana Langkah Berikutnya", size=18.0, bold=True, color=TERRACOTTA)
    next_pts = [
        ("Radius terpisah tiap faktor", "Saat ini semua variabel memakai satu jangkauan 127 tetangga. Tahap lanjut adalah memberi radius berbeda per faktor (Multiscale)."),
        ("Tambah jarak fasilitas kampus", "Memasukkan lokasi perguruan tinggi dan pusat riset untuk menekan sisa error di kota pendidikan."),
        ("Adaptasi data Indonesia", "Membawa mesin CivicScan yang sudah teruji ini ke data kabupaten/kota Indonesia dari BPS."),
    ]
    for i, (lead, txt) in enumerate(next_pts):
        yy = 2.75 + i * 1.25
        s10.text(7.05, yy, 5.4, 0.30, lead, size=14.0, bold=True, color=INK)
        s10.text(7.05, yy + 0.32, 5.4, 0.78, txt, size=13.0, color=STONE, line_spacing=1.30)

    prs.save(str(OUT_PPTX))
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    for idx, im in previews:
        im.save(PREVIEW_DIR / f"slide_{idx:02d}.png")
    print(f"Saved {len(prs.slides)} slides to {OUT_PPTX} and previews to {PREVIEW_DIR}")


if __name__ == "__main__":
    main()
