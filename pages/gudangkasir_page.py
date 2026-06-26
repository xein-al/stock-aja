import csv
import os
import datetime
import customtkinter as ctk
from tkinter import messagebox, simpledialog, filedialog
import database


# ──────────────────────────────────────────────────────────────────────────────
# Pop-up dialog Tambah / Edit Produk — Khusus Kasir
# Harga dan Kategori TIDAK bisa diedit (read-only)
# ──────────────────────────────────────────────────────────────────────────────
class ProdukDialogKasir(ctk.CTkToplevel):
    """
    Modal dialog tambah / edit produk untuk role Kasir.
    - mode "tambah" : kode, nama, stok bisa diisi; harga & kategori wajib diisi tapi diberi info
    - mode "edit"   : hanya STOK yang bisa diubah; harga & kategori dikunci (read-only)
    """

    def __init__(self, parent, mode="tambah", data=None, on_save=None):
        super().__init__(parent)
        self.on_save  = on_save
        self.mode     = mode
        self.kode_lama = data["kode_barang"] if data else None
        self.nama_lama = data["nama_produk"]  if data else None

        judul = "✏️  Edit Stok Produk" if mode == "edit" else "➕  Tambah Produk Baru"
        self.title(judul)
        self.resizable(False, False)
        self.grab_set()
        self.configure(fg_color="#F5F7FA")

        # ── Header ────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="#108B96", corner_radius=0, height=48)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text=judul, font=("Georgia", 15, "bold"),
                     text_color="#FFFFFF").pack(side="left", padx=18)

        # ── Info banner untuk mode edit ───────────────────────────
        if mode == "edit":
            info = ctk.CTkFrame(self, fg_color="#FFF8E1", corner_radius=0)
            info.pack(fill="x")
            ctk.CTkLabel(
                info,
                text="ℹ️  Sebagai Kasir, hanya kolom Stok yang dapat diubah.",
                font=("Arial", 11, "italic"),
                text_color="#B7790A",
            ).pack(padx=16, pady=8, anchor="w")

        # ── Body ──────────────────────────────────────────────────
        body = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=0)
        body.pack(fill="both", expand=True, padx=0, pady=0)

        inner = ctk.CTkFrame(body, fg_color="transparent")
        inner.pack(padx=28, pady=20, fill="both")

        # Helper: buat label + entry biasa
        def field(parent, label, placeholder, width=320):
            ctk.CTkLabel(parent, text=label, anchor="w",
                         font=("Arial", 11), text_color="#555").pack(anchor="w", pady=(10, 2))
            e = ctk.CTkEntry(parent, width=width, height=36,
                             placeholder_text=placeholder, corner_radius=8)
            e.pack(anchor="w")
            return e

        # Helper: buat label + entry DIKUNCI (disabled style)
        def field_locked(parent, label, value, width=320, hint=""):
            ctk.CTkLabel(parent, text=label, anchor="w",
                         font=("Arial", 11), text_color="#555").pack(anchor="w", pady=(10, 2))
            e = ctk.CTkEntry(parent, width=width, height=36, corner_radius=8,
                             fg_color="#ECECEC", text_color="#888",
                             border_color="#DDD")
            e.pack(anchor="w")
            e.insert(0, value)
            e.configure(state="disabled")
            if hint:
                ctk.CTkLabel(parent, text=hint, anchor="w",
                             font=("Arial", 9, "italic"),
                             text_color="#AAA").pack(anchor="w")
            return e

        # Validasi: angka saja
        vcmd = (self.register(lambda P: P.isdigit() or P == ""), "%P")

        # ── Kode Barang ───────────────────────────────────────────
        ctk.CTkLabel(inner, text="Kode Barang", anchor="w",
                     font=("Arial", 11), text_color="#555").pack(anchor="w", pady=(10, 2))
        self.in_code = ctk.CTkEntry(inner, width=320, height=36,
                                    placeholder_text="Scan atau ketik kode barang (angka)",
                                    corner_radius=8,
                                    validate="key", validatecommand=vcmd)
        self.in_code.pack(anchor="w")

        # ── Nama Produk ───────────────────────────────────────────
        self.in_nama = field(inner, "Nama Produk", "Nama produk")

        # ── Baris Harga + Stok ────────────────────────────────────
        row2 = ctk.CTkFrame(inner, fg_color="transparent")
        row2.pack(fill="x")

        col_h = ctk.CTkFrame(row2, fg_color="transparent")
        col_h.pack(side="left", padx=(0, 16))

        col_s = ctk.CTkFrame(row2, fg_color="transparent")
        col_s.pack(side="left")

        if mode == "edit":
            # Harga: dikunci
            harga_fmt = f"Rp {int(data['harga']):,}".replace(",", ".")
            field_locked(col_h, "Harga Jual (Rp)", harga_fmt, width=148,
                         hint="Hanya Admin yang bisa mengubah harga")

            # Stok: bisa diedit
            ctk.CTkLabel(col_s, text="Stok", anchor="w",
                         font=("Arial", 11), text_color="#555").pack(anchor="w", pady=(10, 2))
            self.in_stok = ctk.CTkEntry(col_s, width=90, height=36,
                                        placeholder_text="0", corner_radius=8,
                                        validate="key", validatecommand=vcmd)
            self.in_stok.pack()
        else:
            # Mode tambah: harga bisa diisi
            ctk.CTkLabel(col_h, text="Harga Jual (Rp)", anchor="w",
                         font=("Arial", 11), text_color="#555").pack(anchor="w", pady=(10, 2))
            self.in_harga = ctk.CTkEntry(col_h, width=148, height=36,
                                         placeholder_text="25.000", corner_radius=8)
            self.in_harga.pack()
            self.in_harga.bind("<KeyRelease>", self._format_harga)

            ctk.CTkLabel(col_s, text="Stok", anchor="w",
                         font=("Arial", 11), text_color="#555").pack(anchor="w", pady=(10, 2))
            self.in_stok = ctk.CTkEntry(col_s, width=90, height=36,
                                        placeholder_text="0", corner_radius=8,
                                        validate="key", validatecommand=vcmd)
            self.in_stok.pack()

        # ── Kategori ─────────────────────────────────────────────
        if mode == "edit":
            # Kategori: dikunci
            field_locked(inner, "Kategori", data["kategori"], width=320,
                         hint="Hanya Admin yang bisa mengubah kategori")
        else:
            # Mode tambah: dropdown kategori bisa dipilih
            ctk.CTkLabel(inner, text="Kategori", anchor="w",
                         font=("Arial", 11), text_color="#555").pack(anchor="w", pady=(10, 2))
            self._kategori_list = database.get_semua_kategori() or ["Umum"]
            self.opt_kategori = ctk.CTkOptionMenu(
                inner, values=self._kategori_list,
                width=320, height=36,
                fg_color="#FFFFFF", button_color="#108B96",
                button_hover_color="#0d7a85",
                text_color="#333", font=("Arial", 12),
            )
            self.opt_kategori.set(self._kategori_list[0])
            self.opt_kategori.pack(anchor="w")

        # ── Isi nilai jika mode edit ──────────────────────────────
        if data:
            self.in_code.insert(0, data["kode_barang"])
            self.in_code.configure(state="disabled",
                                   fg_color="#ECECEC", text_color="#888",
                                   border_color="#DDD")
            self.in_nama.insert(0, data["nama_produk"])
            self.in_nama.configure(state="disabled",
                                   fg_color="#ECECEC", text_color="#888",
                                   border_color="#DDD")
            self.in_stok.insert(0, str(data["stok"]))

        # ── Tombol aksi ───────────────────────────────────────────
        btn_frame = ctk.CTkFrame(self, fg_color="#F5F7FA", corner_radius=0)
        btn_frame.pack(fill="x", padx=28, pady=14)

        ctk.CTkButton(btn_frame, text="💾  Simpan", width=130, height=38,
                      fg_color="#108B96", hover_color="#0d7a85",
                      font=("Arial", 13, "bold"),
                      command=self._simpan).pack(side="left", padx=(0, 10))

        ctk.CTkButton(btn_frame, text="✖  Batal", width=90, height=38,
                      fg_color="transparent", border_width=1,
                      border_color="#CCC", text_color="#555",
                      command=self.destroy).pack(side="left")

        self.after(10, self._center)

    def _center(self):
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        dw, dh = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{(sw - dw) // 2}+{(sh - dh) // 2}")

    def _format_harga(self, event=None):
        if event and event.keysym in ("Left", "Right", "Up", "Down",
                                      "Home", "End", "Tab", "BackSpace",
                                      "Delete", "Shift_L", "Shift_R",
                                      "Control_L", "Control_R"):
            return
        raw = self.in_harga.get().replace(".", "").replace(",", "")
        if not raw:
            return
        cleaned = "".join(c for c in raw if c.isdigit())
        if not cleaned:
            return
        try:
            angka = int(cleaned)
        except ValueError:
            return
        formatted = f"{angka:,}".replace(",", ".")
        self.in_harga.delete(0, "end")
        self.in_harga.insert(0, formatted)

    def _simpan(self):
        c = self.kode_lama if self.mode == "edit" else self.in_code.get().strip()
        n = self.nama_lama if self.mode == "edit" else self.in_nama.get().strip()
        s = self.in_stok.get().strip()

        if self.mode == "edit":
            # Hanya stok yang berubah; ambil harga & kategori dari DB
            produk = database.get_produk_by_kode(c)
            h      = str(int(produk["harga"]))
            k      = produk["kategori"]
        else:
            h = self.in_harga.get().strip().replace(".", "").replace(",", "")
            k = self.opt_kategori.get().strip() or "Umum"

        if not all([c, n, h, s]):
            messagebox.showerror("Input Kurang", "Semua kolom wajib diisi!", parent=self)
            return
        try:
            h_int = int(h)
            s_int = int(s)
        except ValueError:
            messagebox.showerror("Input Salah", "Harga dan stok harus berupa angka!", parent=self)
            return

        if self.mode == "tambah":
            if database.get_produk_by_kode(c):
                messagebox.showerror(
                    "Kode Sudah Ada",
                    f"Kode barang '{c}' sudah terdaftar.\nGunakan kode yang berbeda.",
                    parent=self)
                return

        database.simpan_produk(c, n, h_int, s_int, k, kode_lama=self.kode_lama)
        if self.on_save:
            self.on_save()
        messagebox.showinfo("Sukses", f"Produk '{n}' berhasil disimpan!", parent=self)
        self.destroy()


# ──────────────────────────────────────────────────────────────────────────────
# Halaman Gudang Kasir
# ──────────────────────────────────────────────────────────────────────────────
class GudangKasir(ctk.CTkFrame):
    """
    Halaman gudang khusus role Kasir.
    - Boleh tambah produk baru (stok & nama bebas, harga bisa input, kategori pilih dropdown)
    - Edit produk: HANYA stok yang bisa diubah; harga & kategori dikunci
    - Tidak ada tombol Kelola Kategori
    - Tidak ada tombol Hapus Produk
    """

    def __init__(self, parent, controller):
        super().__init__(parent, fg_color="#F5F7FA")
        self.controller = controller

        ctk.CTkLabel(self, text="📦  Gudang — Kelola Stok",
                     font=("Georgia", 22, "bold"),
                     text_color="#1A1A2E").pack(anchor="w", pady=(10, 2), padx=5)
        ctk.CTkLabel(self,
                     text="Tambah produk baru atau perbarui jumlah stok (harga & kategori dikelola Admin)",
                     font=("Arial", 11), text_color="#888").pack(anchor="w", padx=5)

        # ── Toolbar ───────────────────────────────────────────────
        toolbar = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=12)
        toolbar.pack(fill="x", padx=5, pady=10)

        ctk.CTkButton(
            toolbar, text="➕  Tambah Produk", width=150, height=36,
            fg_color="#108B96", hover_color="#0d7a85",
            font=("Arial", 12, "bold"),
            command=self._buka_dialog_tambah,
        ).pack(side="left", padx=12, pady=8)

        ctk.CTkButton(
            toolbar, text="⬇️  Export CSV", width=130, height=36,
            fg_color="#27AE60", hover_color="#1e8449",
            font=("Arial", 12, "bold"),
            command=self.export_csv,
        ).pack(side="left", padx=(0, 8), pady=8)

        # Badge info role
        ctk.CTkLabel(
            toolbar,
            text="🔒 Harga & Kategori hanya bisa diubah oleh Admin",
            font=("Arial", 10, "italic"),
            text_color="#AAA",
        ).pack(side="right", padx=15)

        self.lbl_jumlah = ctk.CTkLabel(toolbar, text="",
                                       font=("Arial", 11), text_color="#AAA")
        self.lbl_jumlah.pack(side="right", padx=8)

        # ── Search Bar ────────────────────────────────────────────
        search_bar = ctk.CTkFrame(self, fg_color="transparent")
        search_bar.pack(fill="x", padx=5, pady=(0, 4))

        ctk.CTkLabel(search_bar, text="🔍  Cari:", font=("Arial", 12),
                     text_color="#555").pack(side="left", padx=(0, 6))

        self.var_search = ctk.StringVar()
        self.var_search.trace_add("write", lambda *_: self.refresh_tabel_gudang())
        self.entry_search = ctk.CTkEntry(
            search_bar, textvariable=self.var_search,
            placeholder_text="Nama produk atau kode barang…",
            width=280, height=34, corner_radius=8)
        self.entry_search.pack(side="left")

        # ── Dropdown Filter Kategori ──────────────────────────────
        ctk.CTkLabel(search_bar, text="Kategori:", font=("Arial", 12),
                     text_color="#555").pack(side="left", padx=(12, 4))

        self._kat_options = ["Semua"] + (database.get_semua_kategori() or [])
        self.var_kategori = ctk.StringVar(value="Semua")
        self.opt_filter_kat = ctk.CTkOptionMenu(
            search_bar,
            values=self._kat_options,
            variable=self.var_kategori,
            width=150, height=34,
            fg_color="#FFFFFF", button_color="#108B96",
            button_hover_color="#0d7a85",
            text_color="#333", font=("Arial", 11),
            dropdown_font=("Arial", 11),
            command=lambda _: self.refresh_tabel_gudang(),
        )
        self.opt_filter_kat.pack(side="left")

        ctk.CTkButton(search_bar, text="✖ Reset", width=70, height=34,
                      fg_color="transparent", border_width=1,
                      border_color="#CCC", text_color="#777",
                      command=self._reset_filter).pack(side="left", padx=6)

        # ── Tabel Produk ──────────────────────────────────────────
        tbl_frame = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=12)
        tbl_frame.pack(fill="both", expand=True, padx=5)

        hdr = ctk.CTkFrame(tbl_frame, fg_color="#EEF2FF", corner_radius=0, height=32)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        for col, w in [("Kode Barang", 180), ("Nama Produk", 200),
                       ("Harga", 120), ("Stok", 80), ("Kategori", 130), ("Aksi", 120)]:
            ctk.CTkLabel(hdr, text=col, width=w,
                         font=("Arial", 11, "bold"), text_color="#555",
                         anchor="w").pack(side="left", padx=6)

        self.scroll = ctk.CTkScrollableFrame(tbl_frame, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, pady=5)

        self.refresh_tabel_gudang()

    # ─────────────────────────────────────────────────────────────
    def _buka_dialog_tambah(self):
        ProdukDialogKasir(self, mode="tambah", data=None,
                          on_save=self.refresh_tabel_gudang)

    def _buka_dialog_edit(self, kode_barang):
        p = database.get_produk_by_kode(kode_barang)
        if not p:
            return
        ProdukDialogKasir(self, mode="edit", data=p,
                          on_save=self.refresh_tabel_gudang)

    def _reset_filter(self):
        self.var_search.set("")
        self.var_kategori.set("Semua")
        self.refresh_tabel_gudang()

    def _refresh_kategori_dropdown(self):
        self._kat_options = ["Semua"] + (database.get_semua_kategori() or [])
        self.opt_filter_kat.configure(values=self._kat_options)
        if self.var_kategori.get() not in self._kat_options:
            self.var_kategori.set("Semua")

    def refresh_tabel_gudang(self):
        for w in self.scroll.winfo_children():
            w.destroy()

        query      = self.var_search.get() if hasattr(self, "var_search") else ""
        kat_filter = self.var_kategori.get() if hasattr(self, "var_kategori") else "Semua"
        semua      = database.get_semua_produk(query)
        self._produk_list = (
            [p for p in semua if p["kategori"] == kat_filter]
            if kat_filter != "Semua" else semua
        )

        self.lbl_jumlah.configure(text=f"{len(self._produk_list)} produk ditemukan")

        for idx, p in enumerate(self._produk_list):
            stok_warna = "#E74C3C" if p["stok"] < 20 else "#27AE60"
            bg = "#F8F9FF" if idx % 2 == 0 else "#FFFFFF"

            row = ctk.CTkFrame(self.scroll, fg_color=bg, corner_radius=6)
            row.pack(fill="x", pady=1)

            ctk.CTkLabel(row, text=p["kode_barang"], width=180, anchor="w",
                         font=("Courier New", 11), text_color="#555").pack(side="left", padx=6)
            ctk.CTkLabel(row, text=p["nama_produk"], width=200, anchor="w",
                         font=("Arial", 12)).pack(side="left", padx=6)

            ctk.CTkLabel(row, text=f"Rp {int(p['harga']):,}".replace(",", "."),
                         width=120, anchor="w",
                         font=("Arial", 12), text_color="#555").pack(side="left", padx=6)

            ctk.CTkLabel(row, text=str(p["stok"]), width=80, anchor="center",
                         font=("Arial", 12, "bold"), text_color=stok_warna).pack(side="left", padx=6)

            ctk.CTkLabel(row, text=p["kategori"], width=130, anchor="w",
                         font=("Arial", 11), text_color="#888").pack(side="left", padx=6)

            # Tombol: hanya Edit Stok (tanpa tombol Hapus)
            aksi = ctk.CTkFrame(row, fg_color="transparent")
            aksi.pack(side="left", padx=4, pady=4)

            c_snap = p["kode_barang"]
            ctk.CTkButton(aksi, text="✏️ Edit Stok", width=100, height=26,
                          fg_color="#7B80DD", hover_color="#6a6fc4",
                          corner_radius=6, font=("Arial", 11),
                          command=lambda c=c_snap: self._buka_dialog_edit(c)).pack(side="left")

    # ─────────────────────────────────────────────────────────────
    def export_csv(self):
        data = getattr(self, "_produk_list", None) or database.get_semua_produk()
        if not data:
            messagebox.showinfo("Kosong", "Tidak ada produk untuk diekspor.", parent=self)
            return

        timestamp    = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"stok_gudang_{timestamp}.csv"

        path = filedialog.asksaveasfilename(
            parent=self, title="Simpan Data Stok CSV",
            defaultextension=".csv", initialfile=default_name,
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
        )
        if not path:
            return

        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["Kode Barang", "Nama Produk", "Harga (Rp)", "Stok", "Kategori"])
                for p in data:
                    writer.writerow([p["kode_barang"], p["nama_produk"],
                                     int(p["harga"]), p["stok"], p["kategori"]])
            messagebox.showinfo("Berhasil",
                                f"Data stok berhasil disimpan:\n{os.path.basename(path)}",
                                parent=self)
        except Exception as e:
            messagebox.showerror("Gagal Export", str(e), parent=self)