import customtkinter as ctk
from tkinter import messagebox
import database


# ─────────────────────────────────────────────────────────────────────────────
# Dialog: Input Jumlah Barang
# ─────────────────────────────────────────────────────────────────────────────
class DialogJumlah(ctk.CTkToplevel):
    """
    Pop-up untuk memasukkan jumlah/nominal setelah produk dipilih.
    """
    def __init__(self, parent, produk: dict, on_confirm):
        super().__init__(parent)
        self.produk     = produk
        self.on_confirm = on_confirm

        self.title("Masukkan Jumlah Barang")
        self.geometry("380x310")
        self.resizable(False, False)
        self.grab_set()

        # ── Header produk ─────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="#108B96", corner_radius=0, height=72)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text=produk["nama_produk"],
                     font=("Georgia", 15, "bold"), text_color="#FFFFFF").pack(pady=(12, 2))
        ctk.CTkLabel(hdr,
                     text=f"Rp {int(produk['harga']):,}".replace(",", ".") +
                          f"  ·  Stok tersedia: {produk['stok']}",
                     font=("Arial", 11), text_color="#C2ECEE").pack()

        # ── Body ──────────────────────────────────────────────────
        body = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=0)
        body.pack(fill="both", expand=True)

        ctk.CTkLabel(body, text="Jumlah yang dibeli:",
                     font=("Arial", 12), text_color="#555").pack(pady=(20, 4))

        spin = ctk.CTkFrame(body, fg_color="transparent")
        spin.pack()

        ctk.CTkButton(spin, text="−", width=44, height=44,
                      fg_color="#EEF2FF", text_color="#333",
                      hover_color="#DDE3FF", font=("Arial", 18, "bold"),
                      corner_radius=8,
                      command=self._kurang).pack(side="left", padx=4)

        self.var_jumlah = ctk.StringVar(value="1")
        self.entry_jml  = ctk.CTkEntry(spin, textvariable=self.var_jumlah,
                                       width=80, height=44,
                                       font=("Arial", 18, "bold"),
                                       justify="center", corner_radius=8)
        self.entry_jml.pack(side="left", padx=4)
        self.entry_jml.bind("<Return>", lambda e: self._konfirmasi())

        ctk.CTkButton(spin, text="+", width=44, height=44,
                      fg_color="#EEF2FF", text_color="#333",
                      hover_color="#DDE3FF", font=("Arial", 18, "bold"),
                      corner_radius=8,
                      command=self._tambah).pack(side="left", padx=4)

        self.lbl_sub = ctk.CTkLabel(body, text="",
                                    font=("Arial", 13, "bold"), text_color="#108B96")
        self.lbl_sub.pack(pady=10)
        self._update_subtotal()
        self.var_jumlah.trace_add("write", lambda *_: self._update_subtotal())

        btn_row = ctk.CTkFrame(body, fg_color="transparent")
        btn_row.pack(pady=(0, 16))

        ctk.CTkButton(btn_row, text="✅  Masukkan ke Keranjang",
                      width=200, height=38,
                      fg_color="#108B96", hover_color="#0d7a85",
                      font=("Arial", 12, "bold"),
                      command=self._konfirmasi).pack(side="left", padx=6)

        ctk.CTkButton(btn_row, text="Batal", width=70, height=38,
                      fg_color="transparent", border_width=1,
                      border_color="#CCC", text_color="#777",
                      command=self.destroy).pack(side="left")

        self.after(10, self._center)
        self.after(100, lambda: (self.entry_jml.focus(), self.entry_jml.select_range(0, "end")))

    def _center(self):
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        dw, dh = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{(sw - dw) // 2}+{(sh - dh) // 2}")

    def _get_jumlah(self) -> int:
        try:
            return max(1, int(self.var_jumlah.get()))
        except ValueError:
            return 1

    def _kurang(self):
        j = self._get_jumlah()
        if j > 1:
            self.var_jumlah.set(str(j - 1))

    def _tambah(self):
        j    = self._get_jumlah()
        stok = self.produk["stok"]
        if j < stok:
            self.var_jumlah.set(str(j + 1))
        else:
            messagebox.showwarning("Stok Tidak Cukup",
                                   f"Maksimal {stok} unit tersedia.", parent=self)

    def _update_subtotal(self):
        sub = self._get_jumlah() * int(self.produk["harga"])
        self.lbl_sub.configure(text=f"Subtotal: Rp {sub:,}".replace(",", "."))

    def _konfirmasi(self):
        j = self._get_jumlah()
        if j <= 0:
            messagebox.showerror("Input Salah", "Jumlah harus minimal 1.", parent=self)
            return
        if j > self.produk["stok"]:
            messagebox.showwarning("Stok Tidak Cukup",
                                   f"Stok hanya {self.produk['stok']} unit.", parent=self)
            return
        self.on_confirm(self.produk, j)
        self.destroy()


# ─────────────────────────────────────────────────────────────────────────────
# Dialog: Pilih Produk — tampilan seperti tabel gudang, search real-time
# ─────────────────────────────────────────────────────────────────────────────
class DialogCariNama(ctk.CTkToplevel):
    """
    Pop-up pencarian produk dengan tabel real-time (mirip gudang).
    Semua produk langsung tampil saat dibuka; search menyaring secara live.
    Setelah memilih baris → DialogJumlah.
    """
    def __init__(self, parent, on_selected=None, keranjang=None):
        super().__init__(parent)
        self.on_selected = on_selected
        self._parent_ref = parent
        self._keranjang  = keranjang or []

        self.title("Cari & Pilih Produk")
        self.geometry("720x560")
        self.resizable(True, True)
        self.minsize(580, 420)
        self.grab_set()

        # ── Header ────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="#108B96", corner_radius=0, height=58)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        hdr_inner = ctk.CTkFrame(hdr, fg_color="transparent")
        hdr_inner.pack(fill="both", expand=True, padx=18)
        ctk.CTkLabel(hdr_inner, text="🔎  Pilih Produk",
                     font=("Georgia", 16, "bold"),
                     text_color="#FFFFFF").pack(side="left", pady=10)
        ctk.CTkLabel(hdr_inner, text="Klik baris produk untuk memilih",
                     font=("Arial", 11), text_color="#C2ECEE").pack(side="left", padx=(10, 0), pady=10)

        ctk.CTkButton(hdr_inner, text="✖  Batal", width=84, height=30,
                      fg_color="#0d7a85", hover_color="#E74C3C",
                      text_color="#FFFFFF", corner_radius=8,
                      font=("Arial", 11),
                      command=self._batal).pack(side="right", pady=10)

        # Tutup dengan tombol X window atau Escape
        self.protocol("WM_DELETE_WINDOW", self._batal)
        self.bind("<Escape>", lambda e: self._batal())

        # ── Search bar + filter kategori ───────────────────────────
        bar = ctk.CTkFrame(self, fg_color="#F7F9FC", corner_radius=0,
                           border_width=0)
        bar.pack(fill="x")

        bar_inner = ctk.CTkFrame(bar, fg_color="transparent")
        bar_inner.pack(fill="x", padx=14, pady=10)

        # Ikon cari
        ctk.CTkLabel(bar_inner, text="🔍", font=("Arial", 14),
                     text_color="#888").pack(side="left", padx=(0, 4))

        # Entry search
        self.var_search = ctk.StringVar()
        self.var_search.trace_add("write", lambda *_: self._refresh_tabel())
        self.entry_cari = ctk.CTkEntry(
            bar_inner, textvariable=self.var_search,
            placeholder_text="Nama produk atau kode barang…",
            height=36, font=("Arial", 12), corner_radius=8,
            border_color="#DDE4F0")
        self.entry_cari.pack(side="left", fill="x", expand=True, padx=(0, 10))

        # Tombol reset
        ctk.CTkButton(bar_inner, text="✖ Reset", width=72, height=36,
                      fg_color="#F0F0F0", hover_color="#E0E0E0",
                      text_color="#555", corner_radius=8, font=("Arial", 11),
                      command=lambda: self.var_search.set("")).pack(side="left")

        # ── Label status ───────────────────────────────────────────
        status_row = ctk.CTkFrame(self, fg_color="transparent")
        status_row.pack(fill="x", padx=16, pady=(4, 0))
        self.lbl_status = ctk.CTkLabel(status_row, text="",
                                       font=("Arial", 11, "italic"), text_color="#888")
        self.lbl_status.pack(side="left")

        # ── Header kolom tabel ─────────────────────────────────────
        tbl_frame = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=12)
        tbl_frame.pack(fill="both", expand=True, padx=12, pady=(6, 12))

        hdr_tbl = ctk.CTkFrame(tbl_frame, fg_color="#EEF2FF", corner_radius=8, height=32)
        hdr_tbl.pack(fill="x", padx=4, pady=(4, 0))
        hdr_tbl.pack_propagate(False)
        for col, w in [("Nama Produk", 260), ("Kode Barang", 180),
                       ("Harga", 130), ("Stok", 80)]:
            ctk.CTkLabel(hdr_tbl, text=col, width=w,
                         font=("Arial", 11, "bold"), text_color="#555",
                         anchor="w").pack(side="left", padx=8)

        self.scroll = ctk.CTkScrollableFrame(tbl_frame, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, pady=4)

        self.after(10, self._center)
        self.after(80, self.entry_cari.focus)

        # Muat semua produk langsung saat dibuka
        self._refresh_tabel()

    def _center(self):
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        dw, dh = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{(sw - dw) // 2}+{(sh - dh) // 2}")

    def _batal(self):
        """Tutup dialog tanpa memilih produk — kembalikan grab ke parent."""
        self.grab_release()
        self.destroy()

    def _reset_filter(self):
        self.var_search.set("")
        self._refresh_tabel()

    # ── Render tabel (real-time) ───────────────────────────────────
    def _refresh_tabel(self):
        for w in self.scroll.winfo_children():
            w.destroy()

        query = self.var_search.get().strip()
        hasil = database.get_semua_produk(query)

        if not hasil:
            pesan = (f"Tidak ada produk yang cocok dengan '{query}'."
                     if query else "Belum ada produk terdaftar.")
            ctk.CTkLabel(self.scroll, text=pesan,
                         text_color="#AAA", font=("Arial", 13)).pack(pady=30)
            self.lbl_status.configure(text="")
            return

        self.lbl_status.configure(
            text=f"{len(hasil)} produk ditemukan — klik baris untuk memilih")

        for idx, p in enumerate(hasil):
            stok_ok    = p["stok"] > 0
            stok_warna = "#27AE60" if stok_ok else "#E74C3C"
            bg         = "#F8F9FF" if idx % 2 == 0 else "#FFFFFF"

            row = ctk.CTkFrame(self.scroll, fg_color=bg, corner_radius=6,
                               cursor="hand2" if stok_ok else "")
            row.pack(fill="x", pady=1)

            ctk.CTkLabel(row, text=p["nama_produk"], width=260, anchor="w",
                         font=("Arial", 12)).pack(side="left", padx=8, pady=6)
            ctk.CTkLabel(row, text=p["kode_barang"], width=180, anchor="w",
                         font=("Courier New", 11), text_color="#555").pack(side="left", padx=6)
            ctk.CTkLabel(row,
                         text=f"Rp {int(p['harga']):,}".replace(",", "."),
                         width=130, anchor="w", font=("Arial", 12)).pack(side="left", padx=6)
            ctk.CTkLabel(row, text=str(p["stok"]), width=80, anchor="center",
                         font=("Arial", 12, "bold"),
                         text_color=stok_warna).pack(side="left", padx=6)

            if stok_ok:
                p_snap = dict(p)
                row.bind("<Button-1>",  lambda e, prod=p_snap: self._pilih(prod))
                for child in row.winfo_children():
                    child.bind("<Button-1>", lambda e, prod=p_snap: self._pilih(prod))
            else:
                lbl_habis = ctk.CTkLabel(row, text="HABIS",
                             font=("Arial", 10, "bold"),
                             text_color="#E74C3C", cursor="hand2")
                lbl_habis.pack(side="left", padx=6)
                p_snap = dict(p)
                row.configure(cursor="hand2")
                row.bind("<Button-1>", lambda e, prod=p_snap: self._pilih_habis(prod))
                for child in row.winfo_children():
                    child.bind("<Button-1>", lambda e, prod=p_snap: self._pilih_habis(prod))

    # ── Pilih produk → buka DialogJumlah ──────────────────────────
    def _pilih(self, produk: dict):
        # Cek stok sisa setelah dikurangi yang sudah ada di keranjang
        sudah = sum(i["jumlah"] for i in self._keranjang
                    if i["kode_barang"] == produk["kode_barang"])
        sisa  = produk["stok"] - sudah
        if sisa <= 0:
            messagebox.showwarning(
                "Stok Penuh",
                f"Semua stok {produk['nama_produk']} sudah ada di keranjang.",
                parent=self)
            return

        prod_sisa         = dict(produk)
        prod_sisa["stok"] = sisa

        self.grab_release()
        self.withdraw()

        def _setelah_konfirmasi(prod, jumlah):
            if self.on_selected:
                self.on_selected(prod, jumlah)
            self.destroy()

        dlg = DialogJumlah(self._parent_ref, prod_sisa, _setelah_konfirmasi)
        dlg.protocol("WM_DELETE_WINDOW", lambda: (self.destroy(), dlg.destroy()))

    def _pilih_habis(self, produk: dict):
        messagebox.showwarning(
            "Stok Habis",
            f"Stok {produk['nama_produk']} sudah habis!",
            parent=self)

    # ── Pre-fill dari KasirPage ────────────────────────────────────
    def prefill(self, query: str):
        """Isi search dengan query dan langsung saring tabel."""
        self.var_search.set(query)


# ─────────────────────────────────────────────────────────────────────────────
# Halaman Kasir
# ─────────────────────────────────────────────────────────────────────────────
class KasirPage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color="#F5F7FA")
        self.controller = controller
        self.keranjang  = []
        self.total      = 0

        ctk.CTkLabel(self, text="🖥️  Kasir",
                     font=("Georgia", 22, "bold"),
                     text_color="#1A1A2E").pack(anchor="w", pady=(10, 2), padx=5)
        ctk.CTkLabel(self, text="Ketik kode barang atau cari produk berdasarkan nama",
                     font=("Arial", 11), text_color="#888").pack(anchor="w", padx=5)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=5, pady=8)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        # ── Panel Kiri ────────────────────────────────────────────
        left = ctk.CTkFrame(body, fg_color="#FFFFFF", corner_radius=12)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        scan = ctk.CTkFrame(left, fg_color="transparent")
        scan.pack(fill="x", padx=15, pady=(12, 4))

        ctk.CTkLabel(scan, text="Kode Barang:", font=("Arial", 11),
                     text_color="#555").pack(side="left", padx=(0, 4))

        self.entry_kode = ctk.CTkEntry(
            scan, placeholder_text="🔍  Ketik kode barang…",
            height=38, font=("Arial", 13), corner_radius=8)
        self.entry_kode.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry_kode.bind("<Return>", lambda e: self.tambah_item_kode())

        ctk.CTkButton(scan, text="Tambah", width=90, height=38,
                      fg_color="#108B96", hover_color="#0d7a85",
                      font=("Arial", 13, "bold"),
                      command=self.tambah_item_kode).pack(side="left")

        nama_row = ctk.CTkFrame(left, fg_color="transparent")
        nama_row.pack(fill="x", padx=15, pady=(0, 10))

        ctk.CTkLabel(nama_row, text="Nama:    ", font=("Arial", 11),
                     text_color="#555").pack(side="left", padx=(0, 4))

        self.entry_nama = ctk.CTkEntry(
            nama_row, placeholder_text="🔤  Ketik nama produk lalu tekan Enter…",
            height=38, font=("Arial", 13), corner_radius=8)
        self.entry_nama.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry_nama.bind("<Return>", lambda e: self._cari_nama_langsung())

        ctk.CTkButton(nama_row, text="🔎 Cari", width=90, height=38,
                      fg_color="#7B80DD", hover_color="#6a6fc4",
                      font=("Arial", 13, "bold"),
                      command=self._buka_dialog_nama).pack(side="left")

        hdr_frame = ctk.CTkFrame(left, fg_color="#EEF2FF", corner_radius=0)
        hdr_frame.pack(fill="x", padx=15)
        for col, w in [("Nama Produk", 200), ("Harga", 90),
                       ("Qty", 55), ("Subtotal", 100), ("", 55)]:
            ctk.CTkLabel(hdr_frame, text=col, width=w,
                         font=("Arial", 11, "bold"), text_color="#555",
                         anchor="w").pack(side="left", padx=4, pady=6)

        self.scroll = ctk.CTkScrollableFrame(left, fg_color="transparent", label_text="")
        self.scroll.pack(fill="both", expand=True, padx=15, pady=5)

        # ── Panel Kanan ───────────────────────────────────────────
        right = ctk.CTkFrame(body, fg_color="#FFFFFF", corner_radius=12)
        right.grid(row=0, column=1, sticky="nsew")

        ctk.CTkLabel(right, text="Ringkasan",
                     font=("Arial", 15, "bold"), text_color="#1A1A2E").pack(pady=(18, 10))

        self.lbl_items = ctk.CTkLabel(right, text="0 item",
                                      text_color="#888", font=("Arial", 12))
        self.lbl_items.pack()

        ctk.CTkFrame(right, height=1, fg_color="#EEE").pack(fill="x", padx=15, pady=12)

        ctk.CTkLabel(right, text="Total Belanja",
                     text_color="#555", font=("Arial", 12)).pack()
        self.lbl_total = ctk.CTkLabel(right, text="Rp 0",
                                      font=("Georgia", 20, "bold"), text_color="#108B96")
        self.lbl_total.pack(pady=4)

        ctk.CTkFrame(right, height=1, fg_color="#EEE").pack(fill="x", padx=15, pady=12)

        ctk.CTkLabel(right, text="Uang Diterima (Rp)",
                     text_color="#555", font=("Arial", 12)).pack(anchor="w", padx=15)
        self.entry_bayar = ctk.CTkEntry(right, placeholder_text="0",
                                        height=36, font=("Arial", 13), corner_radius=8)
        self.entry_bayar.pack(fill="x", padx=15, pady=4)
        self.entry_bayar.bind("<KeyRelease>", self._format_uang_bayar)

        ctk.CTkButton(right, text="Hitung Kembalian", height=36,
                      fg_color="#7B80DD", hover_color="#6a6fc4",
                      command=self.hitung_kembalian).pack(fill="x", padx=15, pady=4)

        self.lbl_kembalian = ctk.CTkLabel(right, text="Kembalian: Rp 0",
                                          font=("Arial", 12, "bold"), text_color="#27AE60")
        self.lbl_kembalian.pack(pady=2)

        ctk.CTkFrame(right, height=1, fg_color="#EEE").pack(fill="x", padx=15, pady=10)

        ctk.CTkButton(right, text="✅  Bayar & Simpan", height=44,
                      fg_color="#108B96", hover_color="#0d7a85",
                      font=("Arial", 14, "bold"),
                      command=self.proses_bayar).pack(fill="x", padx=15, pady=4)

        ctk.CTkButton(right, text="🗑️  Kosongkan", height=36,
                      fg_color="transparent", border_width=1,
                      border_color="#E74C3C", text_color="#E74C3C",
                      hover_color="#FFF0F0",
                      command=self.kosongkan).pack(fill="x", padx=15, pady=4)

        self.entry_kode.focus()

    # ── Tambah via Barcode ────────────────────────────────────────
    def tambah_item_kode(self):
        code = self.entry_kode.get().strip()
        self.entry_kode.delete(0, "end")
        if not code:
            return

        prod = database.get_produk_by_kode(code)
        if not prod:
            messagebox.showwarning(
                "Produk Tidak Ditemukan",
                f"Kode barang '{code}' belum terdaftar.\nTambahkan produk melalui halaman Gudang.",
                parent=self)
            return

        if prod["stok"] <= 0:
            messagebox.showwarning("Stok Habis",
                                   f"Stok {prod['nama_produk']} sudah habis!", parent=self)
            return

        sudah = sum(i["jumlah"] for i in self.keranjang if i["kode_barang"] == prod["kode_barang"])
        sisa  = prod["stok"] - sudah
        if sisa <= 0:
            messagebox.showwarning("Stok Penuh",
                                   f"Semua stok {prod['nama_produk']} sudah ada di keranjang.",
                                   parent=self)
            return

        prod_sisa         = dict(prod)
        prod_sisa["stok"] = sisa
        DialogJumlah(self, prod_sisa, self._masukkan_ke_keranjang_dengan_jumlah)

    # ── Tambah via Nama (Enter di field nama) ─────────────────────
    def _cari_nama_langsung(self):
        query = self.entry_nama.get().strip()
        self.entry_nama.delete(0, "end")
        if not query:
            return

        hasil = database.get_semua_produk(query)
        if not hasil:
            messagebox.showwarning(
                "Tidak Ditemukan",
                f"Tidak ada produk dengan nama mengandung '{query}'.",
                parent=self)
            return

        if len(hasil) == 1:
            prod = hasil[0]
            if prod["stok"] <= 0:
                messagebox.showwarning("Stok Habis",
                                       f"Stok {prod['nama_produk']} sudah habis!", parent=self)
                return
            sudah = sum(i["jumlah"] for i in self.keranjang
                        if i["kode_barang"] == prod["kode_barang"])
            sisa  = prod["stok"] - sudah
            if sisa <= 0:
                messagebox.showwarning("Stok Penuh",
                                       f"Semua stok {prod['nama_produk']} sudah ada di keranjang.",
                                       parent=self)
                return
            prod_sisa         = dict(prod)
            prod_sisa["stok"] = sisa
            DialogJumlah(self, prod_sisa, self._masukkan_ke_keranjang_dengan_jumlah)
        else:
            # Lebih dari 1 hasil → buka dialog dengan query ter-prefill
            self._buka_dialog_nama(query)

    def _buka_dialog_nama(self, query: str = ""):
        """Buka DialogCariNama; semua produk tampil langsung, search real-time."""
        dialog = DialogCariNama(self, on_selected=self._masukkan_ke_keranjang_dengan_jumlah,
                                keranjang=self.keranjang)
        if query:
            dialog.after(80, lambda: dialog.prefill(query))

    # ── Keranjang ─────────────────────────────────────────────────
    def _masukkan_ke_keranjang_dengan_jumlah(self, prod: dict, jumlah: int):
        for item in self.keranjang:
            if item["kode_barang"] == prod["kode_barang"]:
                item["jumlah"]   += jumlah
                item["subtotal"]  = item["jumlah"] * item["harga"]
                self._render_keranjang()
                return

        self.keranjang.append({
            "kode_barang": prod["kode_barang"],
            "nama":        prod["nama_produk"],
            "harga":       int(prod["harga"]),
            "jumlah":      jumlah,
            "subtotal":    jumlah * int(prod["harga"]),
        })
        self._render_keranjang()

    def _render_keranjang(self):
        for w in self.scroll.winfo_children():
            w.destroy()

        self.total = 0
        for idx, item in enumerate(self.keranjang):
            self.total += item["subtotal"]
            row = ctk.CTkFrame(self.scroll,
                               fg_color="#F8F9FF" if idx % 2 == 0 else "#FFFFFF",
                               corner_radius=6)
            row.pack(fill="x", pady=1)

            ctk.CTkLabel(row, text=item["nama"], width=200,
                         anchor="w", font=("Arial", 12)).pack(side="left", padx=4)
            ctk.CTkLabel(row, text=f"Rp {item['harga']:,}".replace(",", "."),
                         width=90, anchor="w", font=("Arial", 12)).pack(side="left", padx=4)

            qty_fr     = ctk.CTkFrame(row, fg_color="transparent")
            qty_fr.pack(side="left", padx=4)
            code_snap  = item["kode_barang"]

            ctk.CTkButton(qty_fr, text="−", width=24, height=24,
                          fg_color="#EEF2FF", text_color="#333",
                          hover_color="#DDE3FF", font=("Arial", 12, "bold"),
                          corner_radius=5,
                          command=lambda c=code_snap: self._kurang_qty(c)).pack(side="left")
            ctk.CTkLabel(qty_fr, text=str(item["jumlah"]), width=30,
                         anchor="center", font=("Arial", 12, "bold")).pack(side="left")
            ctk.CTkButton(qty_fr, text="+", width=24, height=24,
                          fg_color="#EEF2FF", text_color="#333",
                          hover_color="#DDE3FF", font=("Arial", 12, "bold"),
                          corner_radius=5,
                          command=lambda c=code_snap: self._tambah_qty(c)).pack(side="left")

            ctk.CTkLabel(row, text=f"Rp {item['subtotal']:,}".replace(",", "."),
                         width=100, anchor="w", font=("Arial", 12, "bold"),
                         text_color="#108B96").pack(side="left", padx=4)

            ctk.CTkButton(row, text="✕", width=40, height=24,
                          fg_color="#FFE8E8", text_color="#E74C3C",
                          hover_color="#FFCCCC", corner_radius=6,
                          command=lambda c=code_snap: self.hapus_item(c)).pack(side="left", padx=4)

        self.lbl_total.configure(text=f"Rp {self.total:,}".replace(",", "."))
        self.lbl_items.configure(text=f"{len(self.keranjang)} item")
        self.lbl_kembalian.configure(text="Kembalian: Rp 0")

    def _tambah_qty(self, kode_barang):
        prod_db = database.get_produk_by_kode(kode_barang)
        for item in self.keranjang:
            if item["kode_barang"] == kode_barang:
                if item["jumlah"] >= prod_db["stok"]:
                    messagebox.showwarning("Stok Habis",
                                           f"Stok {item['nama']} hanya {prod_db['stok']} unit.",
                                           parent=self)
                    return
                item["jumlah"]   += 1
                item["subtotal"]  = item["jumlah"] * item["harga"]
                break
        self._render_keranjang()

    def _kurang_qty(self, kode_barang):
        for item in self.keranjang:
            if item["kode_barang"] == kode_barang:
                if item["jumlah"] <= 1:
                    self.hapus_item(kode_barang)
                    return
                item["jumlah"]   -= 1
                item["subtotal"]  = item["jumlah"] * item["harga"]
                break
        self._render_keranjang()

    def hapus_item(self, kode_barang):
        self.keranjang = [i for i in self.keranjang if i["kode_barang"] != kode_barang]
        self._render_keranjang()

    def kosongkan(self):
        if self.keranjang and not messagebox.askyesno(
                "Kosongkan?", "Yakin ingin menghapus semua item?", parent=self):
            return
        self.keranjang.clear()
        self._render_keranjang()

    def _format_uang_bayar(self, event=None):
        """Auto-format ribuan dengan titik pada field uang diterima."""
        # Abaikan tombol navigasi/kontrol agar kursor tidak lompat
        if event and event.keysym in ("Left", "Right", "Up", "Down",
                                      "Home", "End", "Tab", "Shift_L",
                                      "Shift_R", "Control_L", "Control_R"):
            return
        raw = self.entry_bayar.get().replace(".", "").replace(",", "")
        if raw == "" or raw == "-":
            return
        try:
            angka = int(raw)
        except ValueError:
            return
        formatted = f"{angka:,}".replace(",", ".")
        self.entry_bayar.delete(0, "end")
        self.entry_bayar.insert(0, formatted)

    def hitung_kembalian(self):
        try:
            bayar = int(self.entry_bayar.get().replace(".", "").replace(",", ""))
        except ValueError:
            messagebox.showerror("Input Salah", "Masukkan angka yang valid.", parent=self)
            return
        if bayar < self.total:
            messagebox.showwarning("Kurang",
                                   "Uang yang diterima kurang dari total belanja.", parent=self)
            return
        kembalian = bayar - self.total
        self.lbl_kembalian.configure(
            text=f"Kembalian: Rp {kembalian:,}".replace(",", "."))

    def proses_bayar(self):
        if not self.keranjang:
            messagebox.showwarning("Keranjang Kosong",
                                   "Tambahkan produk terlebih dahulu.", parent=self)
            return

        for item in self.keranjang:
            database.kurangi_stok(item["kode_barang"], item["jumlah"])

        trx_id = database.tambah_transaksi(
            items=self.keranjang,
            total=self.total,
            kasir=database.current_user["nama"],
        )
        messagebox.showinfo(
            "Transaksi Berhasil",
            f"✅ Transaksi {trx_id} berhasil disimpan!\nTotal: Rp {self.total:,}".replace(",", "."),
            parent=self,
        )
        self.keranjang.clear()
        self._render_keranjang()
        self.entry_bayar.delete(0, "end")