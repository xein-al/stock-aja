import csv
import os
import datetime
import customtkinter as ctk
from tkinter import messagebox, simpledialog, filedialog
import database


# ──────────────────────────────────────────────────────────────────────────────
# Dialog Kelola Kategori (Edit & Delete)
# ──────────────────────────────────────────────────────────────────────────────
class KategoriDialog(ctk.CTkToplevel):
    """Modal dialog untuk melihat, mengedit, dan menghapus kategori produk."""

    def __init__(self, parent, on_close=None):
        super().__init__(parent)
        self.on_close = on_close
        self.title("🏷️  Kelola Kategori")
        self.resizable(False, False)
        self.grab_set()
        self.configure(fg_color="#F5F7FA")

        # ── Header ─────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="#108B96", corner_radius=0, height=48)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text="🏷️  Kelola Kategori Produk",
                     font=("Georgia", 15, "bold"),
                     text_color="#FFFFFF").pack(side="left", padx=18)

        # ── Tambah kategori baru ────────────────────────────────────
        add_row = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=0)
        add_row.pack(fill="x", padx=0, pady=(0, 0))

        inner_add = ctk.CTkFrame(add_row, fg_color="transparent")
        inner_add.pack(padx=20, pady=12, fill="x")

        ctk.CTkLabel(inner_add, text="Nama kategori baru:",
                     font=("Arial", 11), text_color="#555").pack(side="left", padx=(0, 8))

        self.entry_baru = ctk.CTkEntry(inner_add, placeholder_text="Misal: Elektronik",
                                       width=200, height=34, corner_radius=8)
        self.entry_baru.pack(side="left", padx=(0, 8))
        self.entry_baru.bind("<Return>", lambda e: self._tambah())

        ctk.CTkButton(inner_add, text="➕ Tambah", width=100, height=34,
                      fg_color="#108B96", hover_color="#0d7a85",
                      font=("Arial", 11, "bold"), corner_radius=8,
                      command=self._tambah).pack(side="left")

        # ── Separator ──────────────────────────────────────────────
        ctk.CTkFrame(self, height=1, fg_color="#EEE").pack(fill="x", padx=0)

        # ── Header tabel ───────────────────────────────────────────
        tbl_hdr = ctk.CTkFrame(self, fg_color="#EEF2FF", corner_radius=0, height=30)
        tbl_hdr.pack(fill="x")
        tbl_hdr.pack_propagate(False)
        ctk.CTkLabel(tbl_hdr, text="Nama Kategori", width=220,
                     font=("Arial", 11, "bold"), text_color="#555",
                     anchor="w").pack(side="left", padx=14, pady=4)
        ctk.CTkLabel(tbl_hdr, text="Jml Produk", width=90,
                     font=("Arial", 11, "bold"), text_color="#555",
                     anchor="center").pack(side="left")
        ctk.CTkLabel(tbl_hdr, text="Aksi", width=140,
                     font=("Arial", 11, "bold"), text_color="#555",
                     anchor="center").pack(side="left")

        # ── Tabel kategori ─────────────────────────────────────────
        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent",
                                             width=480, height=260)
        self.scroll.pack(fill="both", expand=True, padx=0, pady=4)

        # ── Tutup ──────────────────────────────────────────────────
        ctk.CTkButton(self, text="✖  Tutup", height=36,
                      fg_color="transparent", border_width=1,
                      border_color="#CCC", text_color="#555",
                      command=self._tutup).pack(padx=20, pady=12)

        self._refresh()
        self.after(10, self._center)

    def _center(self):
        self.update_idletasks()
        self.update()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        dw, dh = self.winfo_reqwidth(), self.winfo_reqheight()
        self.geometry(f"{dw}x{dh}+{(sw - dw) // 2}+{(sh - dh) // 2}")

    # ──────────────────────────────────────────────────────────────
    def _refresh(self):
        for w in self.scroll.winfo_children():
            w.destroy()

        kategori_list = database.get_semua_kategori()
        import sqlite3 as _sq
        conn_temp = __import__("database")._get_conn()
        jumlah_map = {}
        for nama in kategori_list:
            row = conn_temp.execute(
                """SELECT COUNT(*) FROM produk p
                   JOIN kategori_produk k ON p.id_kategori = k.id_kategori
                   WHERE k.nama_kategori = ?""", (nama,)
            ).fetchone()
            jumlah_map[nama] = row[0] if row else 0
        conn_temp.close()

        for idx, nama in enumerate(kategori_list):
            bg = "#F8F9FF" if idx % 2 == 0 else "#FFFFFF"
            row = ctk.CTkFrame(self.scroll, fg_color=bg, corner_radius=6)
            row.pack(fill="x", pady=1)

            ctk.CTkLabel(row, text=nama, width=220, anchor="w",
                         font=("Arial", 12)).pack(side="left", padx=14, pady=6)

            jml = jumlah_map.get(nama, 0)
            ctk.CTkLabel(row, text=str(jml), width=90, anchor="center",
                         font=("Arial", 12, "bold"),
                         text_color="#108B96" if jml > 0 else "#AAA").pack(side="left")

            aksi = ctk.CTkFrame(row, fg_color="transparent")
            aksi.pack(side="left", padx=6, pady=4)

            nama_snap = nama
            ctk.CTkButton(aksi, text="✏️ Edit", width=68, height=26,
                          fg_color="#7B80DD", hover_color="#6a6fc4",
                          corner_radius=6, font=("Arial", 11),
                          command=lambda n=nama_snap: self._edit(n)).pack(side="left", padx=(0, 4))

            ctk.CTkButton(aksi, text="🗑️", width=34, height=26,
                          fg_color="#E74C3C", hover_color="#c0392b",
                          corner_radius=6, font=("Arial", 11),
                          command=lambda n=nama_snap: self._hapus(n)).pack(side="left")

    # ──────────────────────────────────────────────────────────────
    def _tambah(self):
        nama = self.entry_baru.get().strip()
        if not nama:
            messagebox.showwarning("Input Kosong", "Masukkan nama kategori baru.", parent=self)
            return
        ok = database.tambah_kategori(nama)
        if ok:
            messagebox.showinfo("Berhasil", f"Kategori '{nama}' ditambahkan.", parent=self)
            self.entry_baru.delete(0, "end")
            self._refresh()
        else:
            messagebox.showerror("Gagal", f"Kategori '{nama}' sudah ada.", parent=self)

    def _edit(self, nama_lama: str):
        nama_baru = simpledialog.askstring(
            "Edit Kategori",
            f"Ubah nama kategori '{nama_lama}' menjadi:",
            initialvalue=nama_lama,
            parent=self,
        )
        if nama_baru is None:
            return
        ok, pesan = database.edit_kategori(nama_lama, nama_baru)
        if ok:
            messagebox.showinfo("Berhasil",
                                f"Kategori berhasil diubah menjadi '{nama_baru}'.", parent=self)
            self._refresh()
        else:
            messagebox.showerror("Gagal", pesan, parent=self)

    def _hapus(self, nama: str):
        if not messagebox.askyesno(
                "Konfirmasi Hapus",
                f"Hapus kategori '{nama}'?\nKategori yang masih dipakai produk tidak bisa dihapus.",
                parent=self):
            return
        ok, pesan = database.hapus_kategori(nama)
        if ok:
            messagebox.showinfo("Dihapus", f"Kategori '{nama}' telah dihapus.", parent=self)
            self._refresh()
        else:
            messagebox.showerror("Tidak Bisa Dihapus", pesan, parent=self)

    def _tutup(self):
        if self.on_close:
            self.on_close()
        self.destroy()


# ──────────────────────────────────────────────────────────────────────────────
# Pop-up dialog Tambah / Edit Produk
# ──────────────────────────────────────────────────────────────────────────────
class ProdukDialog(ctk.CTkToplevel):
    """Modal dialog untuk tambah atau edit produk."""

    def __init__(self, parent, mode="tambah", data=None, on_save=None):
        """
        mode  : "tambah" | "edit"
        data  : dict produk yang akan diedit (kode_barang, nama_produk, harga, stok, kategori)
        on_save : callback(kode_barang, nama, harga, stok, kategori, kode_lama) dipanggil setelah simpan
        """
        super().__init__(parent)
        self.on_save = on_save
        self.mode = mode
        self.kode_lama = data["kode_barang"] if data else None
        self.nama_lama = data["nama_produk"] if data else None

        judul = "✏️  Edit Produk" if mode == "edit" else "➕  Tambah Produk Baru"
        self.title(judul)
        self.resizable(False, False)
        self.grab_set()          # modal
        self.configure(fg_color="#F5F7FA")

        # ── Header ────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="#108B96", corner_radius=0, height=48)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text=judul, font=("Georgia", 15, "bold"),
                     text_color="#FFFFFF").pack(side="left", padx=18)

        # ── Body ──────────────────────────────────────────────────
        body = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=0)
        body.pack(fill="both", expand=True, padx=0, pady=0)

        def field(parent, label, placeholder, width=320):
            ctk.CTkLabel(parent, text=label, anchor="w",
                         font=("Arial", 11), text_color="#555").pack(anchor="w", pady=(10, 2))
            e = ctk.CTkEntry(parent, width=width, height=36,
                             placeholder_text=placeholder,
                             corner_radius=8)
            e.pack(anchor="w")
            return e

        inner = ctk.CTkFrame(body, fg_color="transparent")
        inner.pack(padx=28, pady=20, fill="both")

        # Validasi: kode barang hanya boleh angka
        vcmd = (self.register(lambda P: P.isdigit() or P == ""), "%P")

        ctk.CTkLabel(inner, text="Kode Barang", anchor="w",
                     font=("Arial", 11), text_color="#555").pack(anchor="w", pady=(10, 2))
        self.in_code = ctk.CTkEntry(inner, width=320, height=36,
                                    placeholder_text="Scan atau ketik kode barang (angka)",
                                    corner_radius=8,
                                    validate="key", validatecommand=vcmd)
        self.in_code.pack(anchor="w")

        self.in_nama  = field(inner, "Nama Produk", "Nama produk")

        row2 = ctk.CTkFrame(inner, fg_color="transparent")
        row2.pack(fill="x", pady=(0, 0))

        col_h = ctk.CTkFrame(row2, fg_color="transparent")
        col_h.pack(side="left", padx=(0, 16))
        ctk.CTkLabel(col_h, text="Harga Jual (Rp)", anchor="w",
                     font=("Arial", 11), text_color="#555").pack(anchor="w", pady=(10, 2))
        self.in_harga = ctk.CTkEntry(col_h, width=148, height=36,
                                     placeholder_text="25.000", corner_radius=8)
        self.in_harga.pack()
        self.in_harga.bind("<KeyRelease>", self._format_harga)

        col_s = ctk.CTkFrame(row2, fg_color="transparent")
        col_s.pack(side="left")
        ctk.CTkLabel(col_s, text="Stok", anchor="w",
                     font=("Arial", 11), text_color="#555").pack(anchor="w", pady=(10, 2))
        self.in_stok = ctk.CTkEntry(col_s, width=90, height=36,
                                    placeholder_text="0", corner_radius=8,
                                    validate="key", validatecommand=vcmd)
        self.in_stok.pack()

        # Kategori
        kat_row_lbl = ctk.CTkFrame(inner, fg_color="transparent")
        kat_row_lbl.pack(anchor="w", fill="x", pady=(10, 2))
        ctk.CTkLabel(kat_row_lbl, text="Kategori", anchor="w",
                     font=("Arial", 11), text_color="#555").pack(side="left")
        ctk.CTkButton(kat_row_lbl, text="+ Baru", width=52, height=20,
                      fg_color="#7B80DD", hover_color="#6a6fc4",
                      font=("Arial", 9, "bold"), corner_radius=6,
                      command=self._tambah_kategori_baru).pack(side="left", padx=(8, 0))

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
            harga_fmt = f"{int(data['harga']):,}".replace(",", ".")
            for entry, val in [
                (self.in_code,  data["kode_barang"]),
                (self.in_nama,  data["nama_produk"]),
                (self.in_harga, harga_fmt),
                (self.in_stok,  str(data["stok"])),
            ]:
                entry.insert(0, val)
            if data["kategori"] in self._kategori_list:
                self.opt_kategori.set(data["kategori"])

            # Lock kode barang & nama produk saat edit
            self.in_code.configure(state="disabled",
                                   fg_color="#ECECEC", text_color="#888",
                                   border_color="#DDD")
            self.in_nama.configure(state="disabled",
                                   fg_color="#ECECEC", text_color="#888",
                                   border_color="#DDD")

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

    # ─────────────────────────────────────────────────────────────
    def _tambah_kategori_baru(self):
        nama = simpledialog.askstring(
            "Tambah Kategori Baru", "Masukkan nama kategori baru:", parent=self)
        if not nama:
            return
        nama = nama.strip()
        if not nama:
            return
        if nama in self._kategori_list:
            messagebox.showinfo("Sudah Ada", f"Kategori '{nama}' sudah terdaftar.", parent=self)
            self.opt_kategori.set(nama)
            return
        database.tambah_kategori(nama)
        self._kategori_list = database.get_semua_kategori()
        self.opt_kategori.configure(values=self._kategori_list)
        self.opt_kategori.set(nama)

    def _format_harga(self, event=None):
        """Auto-format ribuan dengan titik pada field harga."""
        if event and event.keysym in ("Left", "Right", "Up", "Down",
                                      "Home", "End", "Tab", "BackSpace",
                                      "Delete", "Shift_L", "Shift_R",
                                      "Control_L", "Control_R"):
            return
        raw = self.in_harga.get().replace(".", "").replace(",", "")
        if raw == "":
            return
        if not raw.isdigit():
            # Hapus karakter non-angka
            cleaned = "".join(c for c in raw if c.isdigit())
            raw = cleaned if cleaned else ""
            if not raw:
                return
        try:
            angka = int(raw)
        except ValueError:
            return
        formatted = f"{angka:,}".replace(",", ".")
        self.in_harga.delete(0, "end")
        self.in_harga.insert(0, formatted)

    def _simpan(self):
        # Kode & nama diambil dari atribut jika mode edit (field-nya disabled)
        c = self.kode_lama if self.mode == "edit" else self.in_code.get().strip()
        n = self.nama_lama if self.mode == "edit" else self.in_nama.get().strip()
        h = self.in_harga.get().strip().replace(".", "").replace(",", "")
        s = self.in_stok.get().strip()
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

        # Cek duplikat kode barang:
        # - mode tambah: kode tidak boleh sudah ada sama sekali
        # - mode edit: kode boleh sama dengan kode_lama (tidak ganti kode),
        #              tapi tidak boleh sama dengan kode produk lain
        if self.mode == "tambah":
            if database.get_produk_by_kode(c):
                messagebox.showerror(
                    "Kode Sudah Ada",
                    f"Kode barang '{c}' sudah terdaftar.\nGunakan kode yang berbeda.",
                    parent=self,
                )
                self.in_code.focus_set()
                return
        elif self.mode == "edit" and c != self.kode_lama:
            if database.get_produk_by_kode(c):
                messagebox.showerror(
                    "Kode Sudah Ada",
                    f"Kode barang '{c}' sudah dipakai produk lain.\nGunakan kode yang berbeda.",
                    parent=self,
                )
                self.in_code.focus_set()
                return

        database.simpan_produk(c, n, h_int, s_int, k, kode_lama=self.kode_lama)
        if self.on_save:
            self.on_save()
        messagebox.showinfo("Sukses", f"Produk '{n}' berhasil disimpan!", parent=self)
        self.destroy()


# ──────────────────────────────────────────────────────────────────────────────
# Halaman Gudang
# ──────────────────────────────────────────────────────────────────────────────
class GudangPage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color="#F5F7FA")
        self.controller = controller

        ctk.CTkLabel(self, text="📦  Gudang — Manajemen Stok",
                     font=("Georgia", 22, "bold"),
                     text_color="#1A1A2E").pack(anchor="w", pady=(10, 2), padx=5)
        ctk.CTkLabel(self, text="Tambah, edit, atau hapus produk dari database stok",
                     font=("Arial", 11), text_color="#888").pack(anchor="w", padx=5)

        # ── Toolbar aksi ──────────────────────────────────────────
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

        ctk.CTkButton(
            toolbar, text="🏷️  Kelola Kategori", width=150, height=36,
            fg_color="#7B80DD", hover_color="#6a6fc4",
            font=("Arial", 12, "bold"),
            command=self._buka_kelola_kategori,
        ).pack(side="left", padx=(0, 8), pady=8)

        self.lbl_jumlah = ctk.CTkLabel(toolbar, text="",
                                       font=("Arial", 11), text_color="#AAA")
        self.lbl_jumlah.pack(side="right", padx=15)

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

        # ── Tabel Produk ─────────────────────────────────────────
        tbl_frame = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=12)
        tbl_frame.pack(fill="both", expand=True, padx=5)

        hdr = ctk.CTkFrame(tbl_frame, fg_color="#EEF2FF", corner_radius=0, height=32)
        hdr.pack(fill="x", padx=0)
        hdr.pack_propagate(False)
        for col, w in [("Kode Barang", 180), ("Nama Produk", 200),
                       ("Harga", 100), ("Stok", 70), ("Kategori", 110), ("Aksi", 160)]:
            ctk.CTkLabel(hdr, text=col, width=w,
                         font=("Arial", 11, "bold"), text_color="#555",
                         anchor="w").pack(side="left", padx=6)

        self.scroll = ctk.CTkScrollableFrame(tbl_frame, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, pady=5)

        self.refresh_tabel_gudang()

    # ─────────────────────────────────────────────────────────────
    def _buka_dialog_tambah(self):
        ProdukDialog(self, mode="tambah", data=None,
                     on_save=self.refresh_tabel_gudang)

    def _buka_dialog_edit(self, kode_barang):
        p = database.get_produk_by_kode(kode_barang)
        if not p:
            return
        ProdukDialog(self, mode="edit", data=p,
                     on_save=self.refresh_tabel_gudang)

    def _buka_kelola_kategori(self):
        """Buka dialog manajemen kategori (edit & hapus)."""
        def _on_close():
            self._refresh_kategori_dropdown()
            self.refresh_tabel_gudang()
        KategoriDialog(self, on_close=_on_close)

    # ─────────────────────────────────────────────────────────────
    def _reset_filter(self):
        self.var_search.set("")
        self.var_kategori.set("Semua")
        self.refresh_tabel_gudang()

    def _refresh_kategori_dropdown(self):
        """Perbarui pilihan dropdown kategori (dipanggil setelah kelola kategori)."""
        self._kat_options = ["Semua"] + (database.get_semua_kategori() or [])
        self.opt_filter_kat.configure(values=self._kat_options)
        if self.var_kategori.get() not in self._kat_options:
            self.var_kategori.set("Semua")

    def refresh_tabel_gudang(self):
        for w in self.scroll.winfo_children():
            w.destroy()

        query = self.var_search.get() if hasattr(self, "var_search") else ""
        kat_filter = self.var_kategori.get() if hasattr(self, "var_kategori") else "Semua"
        semua = database.get_semua_produk(query)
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
                         width=100, anchor="w", font=("Arial", 12)).pack(side="left", padx=6)
            ctk.CTkLabel(row, text=str(p["stok"]), width=70, anchor="center",
                         font=("Arial", 12, "bold"), text_color=stok_warna).pack(side="left", padx=6)
            ctk.CTkLabel(row, text=p["kategori"], width=110, anchor="w",
                         font=("Arial", 11), text_color="#888").pack(side="left", padx=6)

            # Tombol Edit & Hapus bersebelahan
            aksi = ctk.CTkFrame(row, fg_color="transparent")
            aksi.pack(side="left", padx=4, pady=4)

            c_snap = p["kode_barang"]
            ctk.CTkButton(aksi, text="✏️ Edit", width=72, height=26,
                          fg_color="#7B80DD", hover_color="#6a6fc4",
                          corner_radius=6, font=("Arial", 11),
                          command=lambda c=c_snap: self._buka_dialog_edit(c)).pack(side="left", padx=(0, 4))

            ctk.CTkButton(aksi, text="🗑️", width=34, height=26,
                          fg_color="#E74C3C", hover_color="#c0392b",
                          corner_radius=6, font=("Arial", 11),
                          command=lambda c=c_snap: self._hapus_produk(c)).pack(side="left")

    # ─────────────────────────────────────────────────────────────
    def _hapus_produk(self, kode_barang):
        p = database.get_produk_by_kode(kode_barang)
        if not p:
            return
        nama = p["nama_produk"]
        if messagebox.askyesno("Konfirmasi Hapus",
                               f"Hapus produk '{nama}'?\nTindakan ini tidak bisa dibatalkan.",
                               parent=self):
            database.hapus_produk(kode_barang)
            messagebox.showinfo("Dihapus", f"Produk '{nama}' telah dihapus.", parent=self)
            self.refresh_tabel_gudang()

    # ─────────────────────────────────────────────────────────────
    def export_csv(self):
        data = getattr(self, "_produk_list", None)
        if data is None:
            data = database.get_semua_produk()
        if not data:
            messagebox.showinfo("Kosong", "Tidak ada produk untuk diekspor.", parent=self)
            return

        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"stok_gudang_{timestamp}.csv"

        path = filedialog.asksaveasfilename(
            parent=self,
            title="Simpan Data Stok CSV",
            defaultextension=".csv",
            initialfile=default_name,
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
        )
        if not path:
            return

        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["Kode Barang", "Nama Produk", "Harga (Rp)", "Stok", "Kategori"])
                for p in data:
                    writer.writerow([
                        p["kode_barang"],
                        p["nama_produk"],
                        int(p["harga"]),
                        p["stok"],
                        p["kategori"],
                    ])
            messagebox.showinfo("Berhasil",
                                f"Data stok berhasil disimpan:\n{os.path.basename(path)}",
                                parent=self)
        except Exception as e:
            messagebox.showerror("Gagal Export", str(e), parent=self)