import customtkinter as ctk
import database


class DashboardPage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color="#F5F7FA")
        self.controller = controller

        # ── Header ───────────────────────────────────────────────
        ctk.CTkLabel(self, text="📊  Dashboard",
                     font=("Georgia", 22, "bold"),
                     text_color="#1A1A2E").pack(anchor="w", pady=(10, 5), padx=5)
        ctk.CTkLabel(self, text="Ringkasan aktivitas toko hari ini",
                     font=("Arial", 12), text_color="#888").pack(anchor="w", padx=5)

        # ── Baris Kartu Statistik ─────────────────────────────────
        self.cards_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.cards_frame.pack(fill="x", pady=15, padx=5)

        # ── Tabel Stok Menipis ────────────────────────────────────
        sec = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=12)
        sec.pack(fill="both", expand=True, padx=5, pady=5)

        ctk.CTkLabel(sec, text="⚠️  Produk Stok Menipis (< 20)",
                     font=("Arial", 13, "bold"), text_color="#E74C3C").pack(anchor="w", padx=15, pady=(12, 5))

        self.txt_menipis = ctk.CTkTextbox(sec, fg_color="#FFF5F5",
                                          text_color="#333",
                                          font=("Courier New", 12),
                                          corner_radius=8)
        self.txt_menipis.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        self.refresh()

    # ─────────────────────────────────────────────────────────────
    def refresh(self):
        # Hapus kartu lama
        for w in self.cards_frame.winfo_children():
            w.destroy()

        total_produk, stok_menipis, transaksi_hari, pendapatan = database.get_statistik()

        kartu_data = [
            ("📦 Total Produk",       str(total_produk),                         "#7B80DD"),
            ("⚠️ Stok Menipis",       str(stok_menipis),                         "#E74C3C"),
            ("🛒 Transaksi Hari Ini", str(transaksi_hari),                        "#108B96"),
            ("💰 Pendapatan",         f"Rp {pendapatan:,.0f}".replace(",", "."), "#27AE60"),
        ]
        for i, (title, value, color) in enumerate(kartu_data):
            self._buat_kartu(self.cards_frame, title, value, color).grid(
                row=0, column=i, padx=8, pady=5, sticky="nsew")
            self.cards_frame.columnconfigure(i, weight=1)

        # Refresh tabel menipis
        self.txt_menipis.configure(state="normal")
        self.txt_menipis.delete("1.0", "end")
        header = f"{'Kode Barang':<18}{'Nama Produk':<22}{'Stok':<8}{'Kategori'}\n" + "─" * 65 + "\n"
        self.txt_menipis.insert("end", header)

        menipis = database.get_produk_menipis()
        if menipis:
            for p in menipis:
                row = f"{p['kode_barang']:<18}{p['nama_produk']:<22}{p['stok']:<8}{p['kategori']}\n"
                self.txt_menipis.insert("end", row)
        else:
            self.txt_menipis.insert("end", "  ✅  Semua produk memiliki stok yang cukup.\n")
        self.txt_menipis.configure(state="disabled")

    def _buat_kartu(self, parent, title, value, color):
        card = ctk.CTkFrame(parent, height=100, fg_color=color, corner_radius=12)
        card.pack_propagate(False)
        ctk.CTkLabel(card, text=title, text_color="#FFFFFF",
                     font=("Arial", 12, "bold")).pack(anchor="w", padx=15, pady=(14, 2))
        ctk.CTkLabel(card, text=value, text_color="#FFFFFF",
                     font=("Arial", 22, "bold")).pack(anchor="w", padx=15)
        return card