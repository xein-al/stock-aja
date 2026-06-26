import customtkinter as ctk
import database
from pages.login_page import LoginPage
from pages.dashboard_page import DashboardPage
from pages.kasir_page import KasirPage
from pages.gudang_page import GudangPage
from pages.laporan_page import LaporanPage
from pages.pengaturan_page import PengaturanPage
from pages.gudangkasir_page import GudangKasir
from pages.laporan_kasir_page import LaporanKasir

ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("blue")


# ─────────────────────────────────────────────────────────────
# Dialog Konfirmasi Keluar
# ─────────────────────────────────────────────────────────────
class KonfirmasiKeluarDialog(ctk.CTkToplevel):
    """Dialog modal yang muncul sebelum user keluar akun."""

    def __init__(self, parent, nama_user: str, on_confirm):
        super().__init__(parent)
        self.on_confirm = on_confirm
        self.result = False

        # ── Window setup ──────────────────────────────────────
        self.title("Konfirmasi Keluar")
        self.resizable(False, False)
        self.grab_set()          # modal — blokir interaksi ke window lain
        self.focus_force()
        self.lift()

        W, H = 380, 230
        self.geometry(f"{W}x{H}")
        self.configure(fg_color="#FFFFFF")
        self.after(50, lambda: self._center(W, H))

        # ── Ikon & judul ──────────────────────────────────────
        ctk.CTkLabel(self, text="🔐", font=("Arial", 38)).pack(pady=(22, 0))
        ctk.CTkLabel(self, text="Keluar Akun?",
                     font=("Georgia", 16, "bold"),
                     text_color="#1A1A2E").pack(pady=(4, 0))
        ctk.CTkLabel(self,
                     text=f"Anda akan keluar sebagai  {nama_user}.\nSesi aktif akan diakhiri.",
                     font=("Arial", 11), text_color="#666",
                     justify="center").pack(pady=(6, 18))

        # ── Tombol ────────────────────────────────────────────
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(pady=(0, 18))

        ctk.CTkButton(btn_row, text="Batal", width=130, height=36,
                      fg_color="#F0F0F0", hover_color="#E0E0E0",
                      text_color="#333", corner_radius=8,
                      font=("Arial", 12),
                      command=self._batal).pack(side="left", padx=8)

        ctk.CTkButton(btn_row, text="Ya, Keluar", width=130, height=36,
                      fg_color="#E74C3C", hover_color="#C0392B",
                      text_color="#FFFFFF", corner_radius=8,
                      font=("Arial", 12, "bold"),
                      command=self._konfirmasi).pack(side="left", padx=8)

        # Tekan Escape = batal
        self.bind("<Escape>", lambda e: self._batal())
        # Tekan Enter = konfirmasi
        self.bind("<Return>", lambda e: self._konfirmasi())

    def _center(self, W, H):
        self.update()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x  = (sw - W) // 2
        y  = (sh - H) // 2
        self.geometry(f"{W}x{H}+{x}+{y}")
        self.lift()

    def _batal(self):
        self.result = False
        self.grab_release()
        self.destroy()

    def _konfirmasi(self):
        self.result = True
        self.grab_release()
        self.destroy()
        self.on_confirm()


# ─────────────────────────────────────────────────────────────
# Aplikasi Utama
# ─────────────────────────────────────────────────────────────
class StockAjaApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Stock Aja — Sistem Kasir & Manajemen Stok")
        self.minsize(900, 580)
        self.after(0, lambda: self.state("zoomed"))
        self.bind("<F11>", lambda e: self._toggle_fullscreen())
        self.bind("<Escape>", lambda e: self.state("zoomed"))
        self.configure(fg_color="#F5F7FA")
        self.withdraw()

        self._tampilkan_login()

    def _tampilkan_login(self):
        self.login_win = LoginPage(on_success=self._setelah_login)

    def _setelah_login(self):
        self._bangun_ui()
        self.deiconify()
        self.state("zoomed")

    def _bangun_ui(self):
        role = database.current_user["role"]

        header = ctk.CTkFrame(self, height=58, fg_color="#108B96", corner_radius=0)
        header.pack(side="top", fill="x")
        header.pack_propagate(False)

        ctk.CTkLabel(header, text="🟢 Stock Aja",
                     text_color="#FFFFFF", font=("Georgia", 20, "bold")).pack(side="left", padx=20)

        right_hdr = ctk.CTkFrame(header, fg_color="transparent")
        right_hdr.pack(side="right", padx=15)

        ctk.CTkButton(right_hdr, text="Keluar", width=72, height=30,
                      fg_color="#0d7a85", hover_color="#E74C3C",
                      corner_radius=8, font=("Arial", 11),
                      command=self._konfirmasi_logout).pack(side="right", padx=(8, 0))

        ctk.CTkLabel(right_hdr,
                     text=f"👤 {database.current_user['nama']}  ({role})",
                     text_color="#FFFFFF", font=("Arial", 13)).pack(side="right")

        sidebar = ctk.CTkFrame(self, width=210, fg_color="#FFFFFF", corner_radius=0)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        ctk.CTkLabel(sidebar, text="Menu",
                     font=("Arial", 11, "bold"), text_color="#AAA").pack(anchor="w", padx=18, pady=(18, 4))

        self.sidebar_btns = {}

        if role == "Admin":
            menu_items = [
                ("DashboardPage",  "📊  Dashboard"),
                ("KasirPage",      "🖥️  Kasir"),
                ("GudangPage",     "📦  Gudang"),
                ("LaporanPage",    "📈  Laporan"),
                ("PengaturanPage", "⚙️  Pengaturan"),
            ]
        else:
            menu_items = [
                ("KasirPage",    "🖥️  Kasir"),
                ("GudangKasir",  "📦  Tambah Barang"),
                ("LaporanKasir", "📈  Laporan Saya"),
            ]

        for page_name, label in menu_items:
            btn = ctk.CTkButton(
                sidebar, text=label, anchor="w", height=40,
                fg_color="transparent", text_color="#333",
                hover_color="#EEF2FF", corner_radius=8,
                font=("Arial", 13),
                command=lambda p=page_name: self.show_frame(p))
            btn.pack(fill="x", padx=10, pady=2)
            self.sidebar_btns[page_name] = btn

        if role == "Kasir":
            ctk.CTkLabel(sidebar, text="Akses terbatas — Kasir",
                         text_color="#BBB", font=("Arial", 10, "italic")).pack(side="bottom", pady=12)

        self.main_container = ctk.CTkFrame(self, fg_color="#F5F7FA", corner_radius=0)
        self.main_container.pack(side="right", fill="both", expand=True, padx=16, pady=12)
        self.main_container.grid_rowconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        page_classes = [DashboardPage, KasirPage, GudangPage, LaporanPage, PengaturanPage]
        for PageClass in page_classes:
            name = PageClass.__name__
            frame = PageClass(parent=self.main_container, controller=self)
            self.frames[name] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        # Halaman khusus Kasir
        for PageClass in [GudangKasir, LaporanKasir]:
            name = PageClass.__name__
            frame = PageClass(parent=self.main_container, controller=self)
            self.frames[name] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        start_page = "DashboardPage" if role == "Admin" else "KasirPage"
        self.show_frame(start_page)

    def show_frame(self, page_name):
        frame = self.frames[page_name]
        frame.tkraise()

        for name, btn in self.sidebar_btns.items():
            if name == page_name:
                btn.configure(fg_color="#EEF2FF", text_color="#108B96",
                              font=("Arial", 13, "bold"))
            else:
                btn.configure(fg_color="transparent", text_color="#333",
                              font=("Arial", 13))

        if page_name == "GudangPage":
            frame.refresh_tabel_gudang()
        elif page_name == "DashboardPage":
            frame.refresh()
        elif page_name == "LaporanPage":
            frame.refresh()
        elif page_name == "LaporanKasir":
            frame.refresh()
        elif page_name == "PengaturanPage":
            frame.refresh()

    def _toggle_fullscreen(self):
        try:
            if self.attributes("-fullscreen"):
                self.attributes("-fullscreen", False)
                self.state("zoomed")
            else:
                self.attributes("-fullscreen", True)
        except Exception:
            current = self.state()
            self.state("normal" if current == "zoomed" else "zoomed")

    def _konfirmasi_logout(self):
        """Tampilkan dialog konfirmasi sebelum benar-benar keluar."""
        nama = database.current_user["nama"] if database.current_user else "Pengguna"
        KonfirmasiKeluarDialog(parent=self, nama_user=nama, on_confirm=self._logout)

    def _logout(self):
        """Jalankan proses logout setelah dikonfirmasi."""
        database.current_user = None
        for widget in self.winfo_children():
            widget.destroy()
        self.withdraw()
        self._tampilkan_login()


if __name__ == "__main__":
    app = StockAjaApp()
    app.mainloop()