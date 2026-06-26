import csv
import os
import datetime
import calendar
import customtkinter as ctk
from tkinter import messagebox, filedialog
import database


# ─────────────────────────────────────────────────────────────
# Komponen Kalender Popup
# ─────────────────────────────────────────────────────────────
class KalenderPopup(ctk.CTkToplevel):
    """
    Popup kalender mini untuk memilih tanggal.
    on_select(date: datetime.date) dipanggil saat user klik sebuah tanggal.
    """

    HARI  = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
    BULAN = [
        "Januari", "Februari", "Maret", "April", "Mei", "Juni",
        "Juli", "Agustus", "September", "Oktober", "November", "Desember",
    ]

    def __init__(self, parent_widget, on_select, initial_date=None):
        super().__init__()
        self.on_select = on_select
        self.overrideredirect(True)   # tanpa title bar
        self.attributes("-topmost", True)

        today = datetime.date.today()
        self._view     = initial_date or today
        self._today    = today
        self._selected = initial_date

        self.configure(fg_color="#FFFFFF")
        self._build()
        self._posisikan(parent_widget)

        self.bind("<Escape>", lambda e: self.destroy())
        self.bind("<FocusOut>", self._on_focus_out)

    # ── Build UI ──────────────────────────────────────────────
    def _build(self):
        outer = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=14,
                             border_width=1, border_color="#DDE4F0")
        outer.pack(padx=0, pady=0, fill="both", expand=True)

        # Header navigasi
        nav = ctk.CTkFrame(outer, fg_color="#108B96", corner_radius=0, height=44)
        nav.pack(fill="x")
        nav.pack_propagate(False)

        ctk.CTkButton(nav, text="‹", width=34, height=34,
                      fg_color="transparent", hover_color="#0d7a85",
                      text_color="#FFFFFF", font=("Arial", 18, "bold"),
                      command=self._bulan_sebelumnya).pack(side="left", padx=4, pady=5)

        self.lbl_nav = ctk.CTkLabel(nav, text="",
                                    font=("Georgia", 13, "bold"), text_color="#FFFFFF")
        self.lbl_nav.pack(side="left", expand=True)

        ctk.CTkButton(nav, text="›", width=34, height=34,
                      fg_color="transparent", hover_color="#0d7a85",
                      text_color="#FFFFFF", font=("Arial", 18, "bold"),
                      command=self._bulan_berikutnya).pack(side="right", padx=4, pady=5)

        # Header nama hari
        hdr = ctk.CTkFrame(outer, fg_color="#EEF2FF", corner_radius=0, height=26)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        for h in self.HARI:
            ctk.CTkLabel(hdr, text=h, width=36,
                         font=("Arial", 9, "bold"), text_color="#7B80DD").pack(
                side="left", expand=True)

        # Grid tanggal
        self.grid_frame = ctk.CTkFrame(outer, fg_color="#FFFFFF", corner_radius=0)
        self.grid_frame.pack(padx=6, pady=4)

        # Tombol Hari Ini
        ctk.CTkButton(outer, text="Hari Ini", height=28,
                      fg_color="#EEF2FF", hover_color="#D8DDFF",
                      text_color="#108B96", corner_radius=6,
                      font=("Arial", 11, "bold"),
                      command=self._pilih_hari_ini).pack(pady=(0, 8), padx=10, fill="x")

        self._render_kalender()

    def _render_kalender(self):
        for w in self.grid_frame.winfo_children():
            w.destroy()

        self.lbl_nav.configure(
            text=f"{self.BULAN[self._view.month - 1]}  {self._view.year}")

        pertama, jumlah_hari = calendar.monthrange(self._view.year, self._view.month)
        col = pertama   # 0=Sen … 6=Min
        row = 0

        # Sel kosong sebelum hari pertama
        for c in range(pertama):
            ctk.CTkLabel(self.grid_frame, text="", width=36, height=32).grid(
                row=0, column=c, padx=1, pady=1)

        for hari in range(1, jumlah_hari + 1):
            tgl = datetime.date(self._view.year, self._view.month, hari)

            if self._selected and tgl == self._selected:
                fg, txt, weight = "#108B96", "#FFFFFF", "bold"
            elif tgl == self._today:
                fg, txt, weight = "#E8F8FA", "#108B96", "bold"
            else:
                fg, txt, weight = "transparent", "#222222", "normal"

            btn = ctk.CTkButton(
                self.grid_frame,
                text=str(hari),
                width=36, height=32,
                fg_color=fg,
                hover_color="#D0F0F3",
                text_color=txt,
                corner_radius=8,
                font=("Arial", 11, weight),
                command=lambda d=tgl: self._pilih(d),
            )
            btn.grid(row=row, column=col, padx=1, pady=1)

            col += 1
            if col == 7:
                col = 0
                row += 1

    # ── Navigasi ──────────────────────────────────────────────
    def _bulan_sebelumnya(self):
        first = self._view.replace(day=1)
        self._view = (first - datetime.timedelta(days=1)).replace(day=1)
        self._render_kalender()

    def _bulan_berikutnya(self):
        last_day = calendar.monthrange(self._view.year, self._view.month)[1]
        self._view = self._view.replace(day=last_day) + datetime.timedelta(days=1)
        self._render_kalender()

    def _pilih(self, tgl: datetime.date):
        self._selected = tgl
        self.on_select(tgl)
        self.destroy()

    def _pilih_hari_ini(self):
        self._pilih(self._today)

    # ── Posisi & fokus ────────────────────────────────────────
    def _posisikan(self, widget):
        self.update_idletasks()
        x = widget.winfo_rootx()
        y = widget.winfo_rooty() + widget.winfo_height() + 4
        # Pastikan tidak keluar dari layar
        sw = self.winfo_screenwidth()
        pw = self.winfo_reqwidth()
        if x + pw > sw:
            x = sw - pw - 8
        self.geometry(f"+{x}+{y}")
        self.focus_force()

    def _on_focus_out(self, event):
        self.after(120, self._cek_fokus)

    def _cek_fokus(self):
        try:
            focused = self.focus_get()
            if focused is None or str(focused) == ".":
                self.destroy()
        except Exception:
            self.destroy()


# ─────────────────────────────────────────────────────────────
# Widget Tombol Tanggal
# ─────────────────────────────────────────────────────────────
class TombolTanggal(ctk.CTkFrame):
    """
    Tombol yang menampilkan tanggal terpilih dan membuka KalenderPopup saat diklik.
    API publik: .get_date() → datetime.date | None,  .reset()
    """

    def __init__(self, parent, placeholder="Pilih tanggal", on_change=None, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._tanggal: datetime.date | None = None
        self._placeholder = placeholder
        self._on_change   = on_change
        self._popup       = None

        self._btn = ctk.CTkButton(
            self,
            text=f"📅  {placeholder}",
            width=155, height=34,
            fg_color="#F4F6FF", hover_color="#E8ECFF",
            text_color="#999", corner_radius=8,
            border_width=1, border_color="#DDE4F0",
            font=("Arial", 11),
            anchor="w",
            command=self._toggle_popup,
        )
        self._btn.pack(fill="both", expand=True)

    def _toggle_popup(self):
        if self._popup and self._popup.winfo_exists():
            self._popup.destroy()
            self._popup = None
            return
        self._popup = KalenderPopup(
            parent_widget=self._btn,
            on_select=self._on_pilih,
            initial_date=self._tanggal,
        )

    def _on_pilih(self, tgl: datetime.date):
        self._tanggal = tgl
        self._btn.configure(
            text=f"📅  {tgl.strftime('%d/%m/%Y')}",
            text_color="#1A1A2E",
            fg_color="#E8F8FA",
            border_color="#108B96",
        )
        if self._on_change:
            self._on_change()

    def get_date(self) -> datetime.date | None:
        return self._tanggal

    def reset(self):
        self._tanggal = None
        self._btn.configure(
            text=f"📅  {self._placeholder}",
            text_color="#999",
            fg_color="#F4F6FF",
            border_color="#DDE4F0",
        )


# ─────────────────────────────────────────────────────────────
# Halaman Laporan
# ─────────────────────────────────────────────────────────────
class LaporanPage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color="#F5F7FA")
        self.controller  = controller
        self._data_semua = []
        self._data       = []

        ctk.CTkLabel(self, text="📈  Laporan Penjualan",
                     font=("Georgia", 22, "bold"),
                     text_color="#1A1A2E").pack(anchor="w", pady=(10, 2), padx=5)
        ctk.CTkLabel(self, text="Riwayat semua transaksi yang telah diproses",
                     font=("Arial", 11), text_color="#888").pack(anchor="w", padx=5)

        # ── Toolbar Atas ──────────────────────────────────────
        toolbar = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=12)
        toolbar.pack(fill="x", padx=5, pady=(10, 4))

        ctk.CTkButton(toolbar, text="🔄 Refresh", width=110, height=34,
                      fg_color="#108B96", hover_color="#0d7a85",
                      command=self.refresh).pack(side="left", padx=12, pady=8)

        ctk.CTkButton(toolbar, text="⬇️  Export CSV", width=130, height=34,
                      fg_color="#27AE60", hover_color="#1e8449",
                      font=("Arial", 12, "bold"),
                      command=self.export_csv).pack(side="left", padx=(0, 8), pady=8)

        self.lbl_ringkasan = ctk.CTkLabel(toolbar, text="",
                                          font=("Arial", 12, "bold"), text_color="#555")
        self.lbl_ringkasan.pack(side="right", padx=15)

        # ── Toolbar Filter ────────────────────────────────────
        filter_bar = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=12)
        filter_bar.pack(fill="x", padx=5, pady=(0, 8))

        # Search
        ctk.CTkLabel(filter_bar, text="🔍", font=("Arial", 14),
                     text_color="#888").pack(side="left", padx=(12, 2), pady=8)
        self.var_search = ctk.StringVar()
        self.var_search.trace_add("write", lambda *_: self._terapkan_filter())
        ctk.CTkEntry(filter_bar, textvariable=self.var_search,
                     placeholder_text="Cari ID transaksi atau kasir…",
                     width=230, height=34, corner_radius=8,
                     border_color="#DDE4F0",
                     font=("Arial", 12)).pack(side="left", padx=(0, 14), pady=8)

        # Label Tanggal
        ctk.CTkLabel(filter_bar, text="Tanggal:",
                     font=("Arial", 11, "bold"), text_color="#555").pack(side="left", padx=(0, 6))

        # Tombol kalender DARI
        self.tgl_dari = TombolTanggal(filter_bar,
                                      placeholder="Dari tanggal",
                                      on_change=self._terapkan_filter)
        self.tgl_dari.pack(side="left", padx=(0, 4), pady=8)

        ctk.CTkLabel(filter_bar, text="s/d",
                     font=("Arial", 11), text_color="#888").pack(side="left", padx=4)

        # Tombol kalender SAMPAI
        self.tgl_sampai = TombolTanggal(filter_bar,
                                        placeholder="Sampai tanggal",
                                        on_change=self._terapkan_filter)
        self.tgl_sampai.pack(side="left", padx=(0, 10), pady=8)

        # Reset filter
        ctk.CTkButton(filter_bar, text="✕ Reset", width=80, height=34,
                      fg_color="#F0F0F0", hover_color="#E0E0E0",
                      text_color="#555", corner_radius=8, font=("Arial", 11),
                      command=self._reset_filter).pack(side="left", padx=(0, 12), pady=8)

        # Status filter
        self.lbl_filter_status = ctk.CTkLabel(filter_bar, text="",
                                              font=("Arial", 10, "italic"),
                                              text_color="#E67E22")
        self.lbl_filter_status.pack(side="right", padx=12)

        # ── Tabel ─────────────────────────────────────────────
        tbl = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=12)
        tbl.pack(fill="both", expand=True, padx=5)

        hdr = ctk.CTkFrame(tbl, fg_color="#EEF2FF", corner_radius=0, height=32)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        for col, w in [("ID Transaksi", 110), ("Tanggal", 140),
                       ("Kasir", 140), ("Total Item", 90), ("Total Bayar", 120),
                       ("Aksi", 80)]:
            ctk.CTkLabel(hdr, text=col, width=w,
                         font=("Arial", 11, "bold"), text_color="#555",
                         anchor="w").pack(side="left", padx=6)

        self.scroll = ctk.CTkScrollableFrame(tbl, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, pady=5)

        self.refresh()

    # ─────────────────────────────────────────────────────────
    def refresh(self):
        self._data_semua = database.get_semua_transaksi()
        self._terapkan_filter()

    def _parse_tanggal(self, tgl_str: str) -> datetime.date | None:
        for fmt in ("%d/%m/%Y %H:%M", "%d/%m/%Y"):
            try:
                return datetime.datetime.strptime(tgl_str.strip(), fmt).date()
            except ValueError:
                continue
        return None

    def _terapkan_filter(self):
        keyword    = self.var_search.get().strip().lower()
        tgl_dari   = self.tgl_dari.get_date()
        tgl_sampai = self.tgl_sampai.get_date()

        hasil = []
        for trx in self._data_semua:
            if keyword:
                if not (keyword in trx["id"].lower() or keyword in trx["kasir"].lower()):
                    continue
            if tgl_dari or tgl_sampai:
                tgl_trx = self._parse_tanggal(trx["tanggal"])
                if tgl_trx is None:
                    continue
                if tgl_dari   and tgl_trx < tgl_dari:
                    continue
                if tgl_sampai and tgl_trx > tgl_sampai:
                    continue
            hasil.append(trx)

        self._data = hasil

        filter_aktif = bool(keyword or tgl_dari or tgl_sampai)
        if filter_aktif:
            selisih = len(self._data_semua) - len(hasil)
            self.lbl_filter_status.configure(
                text=f"Filter aktif — {selisih} transaksi disembunyikan")
        else:
            self.lbl_filter_status.configure(text="")

        self._render_tabel(hasil)

    def _render_tabel(self, data: list):
        for w in self.scroll.winfo_children():
            w.destroy()

        if not data:
            pesan = ("Tidak ada transaksi yang sesuai filter."
                     if self._data_semua else
                     "Belum ada transaksi yang tercatat.")
            ctk.CTkLabel(self.scroll, text=pesan,
                         text_color="#AAA", font=("Arial", 13)).pack(pady=30)
            self.lbl_ringkasan.configure(text="")
            return

        total_pendapatan = 0
        for idx, trx in enumerate(data):
            total_pendapatan += trx["total"]
            bg = "#F8F9FF" if idx % 2 == 0 else "#FFFFFF"
            row = ctk.CTkFrame(self.scroll, fg_color=bg, corner_radius=6)
            row.pack(fill="x", pady=1)

            ctk.CTkLabel(row, text=trx["id"], width=110, anchor="w",
                         font=("Courier New", 11, "bold"),
                         text_color="#7B80DD").pack(side="left", padx=6)
            ctk.CTkLabel(row, text=trx["tanggal"], width=140, anchor="w",
                         font=("Arial", 11)).pack(side="left", padx=6)
            ctk.CTkLabel(row, text=trx["kasir"], width=140, anchor="w",
                         font=("Arial", 11)).pack(side="left", padx=6)
            ctk.CTkLabel(row, text=str(trx["jumlah_item"]), width=90, anchor="center",
                         font=("Arial", 11)).pack(side="left", padx=6)
            ctk.CTkLabel(row,
                         text=f"Rp {int(trx['total']):,}".replace(",", "."),
                         width=120, anchor="w",
                         font=("Arial", 12, "bold"),
                         text_color="#27AE60").pack(side="left", padx=6)

            trx_id_snap = trx["id"]
            ctk.CTkButton(row, text="🗑 Hapus", width=80, height=26,
                          fg_color="#FFE8E8", text_color="#E74C3C",
                          hover_color="#FFCCCC", corner_radius=6,
                          font=("Arial", 10, "bold"),
                          command=lambda tid=trx_id_snap: self._hapus_transaksi(tid),
                          ).pack(side="left", padx=6, pady=4)

        self.lbl_ringkasan.configure(
            text=f"{len(data)} transaksi  ·  Total: Rp {int(total_pendapatan):,}".replace(",", "."))

    def _hapus_transaksi(self, trx_id: str):
        if not messagebox.askyesno(
                "Hapus Transaksi",
                f"Yakin ingin menghapus transaksi {trx_id}?\nData yang dihapus tidak dapat dikembalikan.",
                parent=self):
            return
        ok, pesan = database.hapus_transaksi(trx_id)
        if ok:
            self.refresh()
        else:
            messagebox.showerror("Gagal Hapus", pesan, parent=self)

    def _reset_filter(self):
        self.var_search.set("")
        self.tgl_dari.reset()
        self.tgl_sampai.reset()
        self._terapkan_filter()

    def export_csv(self):
        data = self._data or database.get_semua_transaksi()
        if not data:
            messagebox.showinfo("Kosong", "Tidak ada data transaksi untuk diekspor.", parent=self)
            return

        timestamp   = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"laporan_transaksi_{timestamp}.csv"

        path = filedialog.asksaveasfilename(
            parent=self,
            title="Simpan Laporan CSV",
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
        )
        if not path:
            return

        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["ID Transaksi", "Tanggal", "Kasir",
                                 "Total Item", "Total Bayar (Rp)"])
                for trx in data:
                    writer.writerow([
                        trx["id"], trx["tanggal"], trx["kasir"],
                        trx["jumlah_item"], int(trx["total"]),
                    ])
            messagebox.showinfo("Berhasil",
                                f"Laporan berhasil disimpan:\n{os.path.basename(path)}",
                                parent=self)
        except Exception as e:
            messagebox.showerror("Gagal Export", str(e), parent=self)