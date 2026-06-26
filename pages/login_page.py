import customtkinter as ctk
from tkinter import messagebox
import database


class LoginPage(ctk.CTkToplevel):
    def __init__(self, on_success):
        super().__init__()
        self.on_success = on_success
        self.title("Stock Aja — Login")
        self.configure(fg_color="#108B96")
        self.resizable(True, True)
        self.grab_set()
        self.after(0, lambda: self.state("zoomed"))

        # ── Latar teal penuh, kartu di tengah pakai pack ──────────
        outer = ctk.CTkFrame(self, fg_color="#108B96", corner_radius=0)
        outer.pack(fill="both", expand=True)

        # Kartu selalu di tengah — pack + anchor center
        card = ctk.CTkFrame(outer, fg_color="#F0F4F8", corner_radius=20,
                            width=440, height=500)
        card.pack(expand=True)          # expand=True → selalu di tengah
        card.pack_propagate(False)      # pertahankan ukuran 440×500

        # ── Logo / Judul ──────────────────────────────────────────
        top = ctk.CTkFrame(card, fg_color="#108B96",
                           corner_radius=0, height=140)
        top.pack(fill="x")
        top.pack_propagate(False)

        ctk.CTkLabel(top, text="🟢 Stock Aja",
                     font=("Georgia", 28, "bold"),
                     text_color="#FFFFFF").pack(pady=(30, 4))
        ctk.CTkLabel(top, text="Sistem Kasir & Manajemen Stok",
                     font=("Arial", 12),
                     text_color="#C2ECEE").pack()

        # ── Form ──────────────────────────────────────────────────
        form = ctk.CTkFrame(card, fg_color="#FFFFFF", corner_radius=16)
        form.pack(fill="both", expand=True, padx=30, pady=20)

        ctk.CTkLabel(form, text="Masuk ke Akun Anda",
                     font=("Arial", 15, "bold"),
                     text_color="#1A1A2E").pack(pady=(20, 15))

        ctk.CTkLabel(form, text="Username", anchor="w",
                     text_color="#555", font=("Arial", 12)).pack(fill="x", padx=20)
        self.entry_user = ctk.CTkEntry(form, placeholder_text="Masukkan Username",
                                       height=38, corner_radius=8)
        self.entry_user.pack(fill="x", padx=20, pady=(2, 10))

        ctk.CTkLabel(form, text="Password", anchor="w",
                     text_color="#555", font=("Arial", 12)).pack(fill="x", padx=20)
        self.entry_pass = ctk.CTkEntry(form, placeholder_text="Masukkan Password",
                                       show="•", height=38, corner_radius=8)
        self.entry_pass.pack(fill="x", padx=20, pady=(2, 20))
        self.entry_pass.bind("<Return>", lambda e: self.login())

        ctk.CTkButton(form, text="Masuk", height=42, corner_radius=10,
                      fg_color="#108B96", hover_color="#0d7a85",
                      font=("Arial", 14, "bold"),
                      command=self.login).pack(fill="x", padx=20)

        self.after(100, self.entry_user.focus)

    # ─────────────────────────────────────────────────────────────
    def login(self):
        usr = self.entry_user.get().strip()
        pwd = self.entry_pass.get().strip()

        user_data = database.login(usr, pwd)
        if user_data:
            database.current_user = user_data
            self.destroy()
            self.on_success()
            return

        messagebox.showerror("Login Gagal", "Username atau password salah!", parent=self)
        self.entry_pass.delete(0, "end")
        self.entry_pass.focus()