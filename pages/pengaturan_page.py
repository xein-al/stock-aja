import customtkinter as ctk
from tkinter import messagebox
import database


class DialogPengguna(ctk.CTkToplevel):
    """
    Pop-up untuk menambah atau mengedit data pengguna.
    Mode edit: data awal diisi dari `data_pengguna`.
    """
    def __init__(self, parent, on_save, data_pengguna: dict | None = None):
        super().__init__(parent)
        self.on_save = on_save
        self.data_pengguna = data_pengguna
        self.is_edit = data_pengguna is not None

        judul = "Edit Pengguna" if self.is_edit else "Tambah Pengguna Baru"
        self.title(judul)
        self.geometry("420x460")
        self.resizable(False, False)
        self.grab_set()

        hdr = ctk.CTkFrame(self, fg_color="#108B96", corner_radius=0, height=64)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        ctk.CTkLabel(hdr, text=("✏️  " if self.is_edit else "➕  ") + judul,
                     font=("Georgia", 15, "bold"), text_color="#FFFFFF").pack(
                         expand=True, anchor="w", padx=20)

        form = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=0)
        form.pack(fill="both", expand=True)

        def lbl(text):
            ctk.CTkLabel(form, text=text, anchor="w",
                         font=("Arial", 11), text_color="#555").pack(
                             fill="x", padx=24, pady=(12, 2))

        lbl("Username")
        self.entry_user = ctk.CTkEntry(form, height=36, corner_radius=8,
                                       placeholder_text="contoh: kasir2")
        self.entry_user.pack(fill="x", padx=24)

        lbl("Nama Lengkap")
        self.entry_nama = ctk.CTkEntry(form, height=36, corner_radius=8,
                                       placeholder_text="Nama lengkap pengguna")
        self.entry_nama.pack(fill="x", padx=24)

        lbl("Password")
        self.entry_pass = ctk.CTkEntry(form, height=36, corner_radius=8,
                                       show="•", placeholder_text="Minimal 6 karakter")
        self.entry_pass.pack(fill="x", padx=24)

        self._show_pass = False
        ctk.CTkButton(form, text="👁 Tampilkan Password", height=28,
                      fg_color="transparent", text_color="#108B96",
                      hover_color="#EEF2FF", anchor="w",
                      font=("Arial", 11),
                      command=self._toggle_pass).pack(anchor="w", padx=24, pady=(2, 0))

        lbl("Role")
        self.opt_role = ctk.CTkOptionMenu(
            form, values=["kasir", "admin"],
            height=36, corner_radius=8,
            fg_color="#FFFFFF", button_color="#108B96",
            button_hover_color="#0d7a85", text_color="#333",
            font=("Arial", 12),
        )
        self.opt_role.set("kasir")
        self.opt_role.pack(fill="x", padx=24)

        if self.is_edit:
            self.entry_user.insert(0, data_pengguna.get("username", ""))
            self.entry_nama.insert(0, data_pengguna.get("nama_lengkap", ""))
            self.entry_pass.insert(0, data_pengguna.get("password", ""))
            self.opt_role.set(data_pengguna.get("level", "kasir"))

        btn_row = ctk.CTkFrame(form, fg_color="transparent")
        btn_row.pack(fill="x", padx=24, pady=20)

        ctk.CTkButton(btn_row,
                      text="💾  Simpan" if self.is_edit else "➕  Tambah",
                      height=38, fg_color="#108B96", hover_color="#0d7a85",
                      font=("Arial", 12, "bold"),
                      command=self._simpan).pack(side="left", padx=(0, 8))

        ctk.CTkButton(btn_row, text="Batal", height=38,
                      fg_color="transparent", border_width=1,
                      border_color="#CCC", text_color="#777",
                      command=self.destroy).pack(side="left")

        self.after(10, self._center)
        self.after(100, self.entry_user.focus)

    def _center(self):
        self.update_idletasks()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        dw, dh = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{(sw - dw) // 2}+{(sh - dh) // 2}")

    def _toggle_pass(self):
        self._show_pass = not self._show_pass
        self.entry_pass.configure(show="" if self._show_pass else "•")

    def _simpan(self):
        username     = self.entry_user.get().strip()
        nama_lengkap = self.entry_nama.get().strip()
        password     = self.entry_pass.get().strip()
        level        = self.opt_role.get()

        if not username or not nama_lengkap or not password:
            messagebox.showerror("Input Kurang", "Semua kolom wajib diisi!", parent=self)
            return
        if len(password) < 6:
            messagebox.showerror("Password Lemah",
                                 "Password minimal 6 karakter.", parent=self)
            return

        if self.is_edit:
            ok, pesan = database.update_pengguna(
                self.data_pengguna["id_pengguna"],
                username, nama_lengkap, password, level,
            )
        else:
            ok, pesan = database.tambah_pengguna(username, nama_lengkap, password, level)

        if ok:
            self.on_save()
            self.destroy()
        else:
            messagebox.showerror("Gagal", pesan, parent=self)


class PengaturanPage(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent, fg_color="#F5F7FA")
        self.controller = controller

        ctk.CTkLabel(self, text="⚙️  Pengaturan",
                     font=("Georgia", 22, "bold"),
                     text_color="#1A1A2E").pack(anchor="w", pady=(10, 2), padx=5)

        profil = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=12)
        profil.pack(fill="x", padx=5, pady=10)

        ctk.CTkLabel(profil, text="Profil Pengguna Aktif",
                     font=("Arial", 14, "bold"), text_color="#1A1A2E").pack(
                         anchor="w", padx=15, pady=(15, 8))

        row_profil = ctk.CTkFrame(profil, fg_color="transparent")
        row_profil.pack(fill="x", padx=15, pady=(0, 15))

        avatar = ctk.CTkFrame(row_profil, width=56, height=56,
                              fg_color="#108B96", corner_radius=28)
        avatar.pack(side="left")
        avatar.pack_propagate(False)
        ctk.CTkLabel(avatar, text="👤", font=("Arial", 24)).pack(expand=True)

        info = ctk.CTkFrame(row_profil, fg_color="transparent")
        info.pack(side="left", padx=12)
        self.lbl_nama_profil = ctk.CTkLabel(info, text="",
                                            font=("Arial", 15, "bold"), text_color="#1A1A2E")
        self.lbl_nama_profil.pack(anchor="w")
        self.lbl_role_profil = ctk.CTkLabel(info, text="",
                                            font=("Arial", 12), text_color="#888")
        self.lbl_role_profil.pack(anchor="w")

        ctk.CTkButton(row_profil, text="✏️ Edit Profil Saya", width=140, height=34,
                      fg_color="#7B80DD", hover_color="#6a6fc4",
                      font=("Arial", 11, "bold"),
                      command=self._edit_profil_sendiri).pack(side="right", padx=8)

        self.sec_user = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=12)
        self.sec_user.pack(fill="both", expand=True, padx=5, pady=5)

        sec_hdr = ctk.CTkFrame(self.sec_user, fg_color="transparent")
        sec_hdr.pack(fill="x", padx=15, pady=(15, 8))

        ctk.CTkLabel(sec_hdr, text="Manajemen Pengguna",
                     font=("Arial", 14, "bold"), text_color="#1A1A2E").pack(side="left")

        ctk.CTkButton(sec_hdr, text="➕  Tambah Pengguna", width=155, height=32,
                      fg_color="#108B96", hover_color="#0d7a85",
                      font=("Arial", 11, "bold"),
                      command=self._tambah_pengguna).pack(side="right")

        hdr = ctk.CTkFrame(self.sec_user, fg_color="#EEF2FF", corner_radius=0, height=30)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        for col, w in [("Username", 130), ("Nama Lengkap", 190), ("Role", 90), ("Aksi", 160)]:
            ctk.CTkLabel(hdr, text=col, width=w,
                         font=("Arial", 11, "bold"), text_color="#555",
                         anchor="w").pack(side="left", padx=6)

        self.scroll_user = ctk.CTkScrollableFrame(
            self.sec_user, fg_color="transparent", height=140)
        self.scroll_user.pack(fill="both", expand=True, pady=5)

        self.refresh()

    def refresh(self):
        user = database.current_user
        if user:
            self.lbl_nama_profil.configure(text=user["nama"])
            self.lbl_role_profil.configure(
                text=f"Role: {user['role']}  ·  Username: {user['username']}")

        if user and user["role"] != "Admin":
            self.sec_user.pack_forget()
            return

        self.sec_user.pack(fill="both", expand=True, padx=5, pady=5)
        self._render_tabel_pengguna()

    def _render_tabel_pengguna(self):
        for w in self.scroll_user.winfo_children():
            w.destroy()

        pengguna_list = database.get_semua_pengguna()
        for idx, data in enumerate(pengguna_list):
            bg = "#F8F9FF" if idx % 2 == 0 else "#FFFFFF"
            row = ctk.CTkFrame(self.scroll_user, fg_color=bg, corner_radius=6)
            row.pack(fill="x", pady=1)

            ctk.CTkLabel(row, text=data["username"], width=130, anchor="w",
                         font=("Courier New", 11)).pack(side="left", padx=6)
            ctk.CTkLabel(row, text=data["nama_lengkap"], width=190, anchor="w",
                         font=("Arial", 11)).pack(side="left", padx=6)

            role_color = "#108B96" if data["level"] == "admin" else "#7B80DD"
            ctk.CTkLabel(row, text=data["level"].capitalize(), width=90, anchor="w",
                         font=("Arial", 11, "bold"),
                         text_color=role_color).pack(side="left", padx=6)

            aksi = ctk.CTkFrame(row, fg_color="transparent")
            aksi.pack(side="left", padx=4, pady=3)

            data_snap = dict(data)
            ctk.CTkButton(aksi, text="✏️ Edit", width=68, height=26,
                          fg_color="#7B80DD", hover_color="#6a6fc4",
                          corner_radius=6, font=("Arial", 11),
                          command=lambda d=data_snap: self._edit_pengguna(d)).pack(
                              side="left", padx=(0, 4))

            is_self = (database.current_user and
                       data["username"] == database.current_user.get("username"))
            ctk.CTkButton(aksi, text="🗑 Hapus", width=68, height=26,
                          fg_color="#E74C3C" if not is_self else "#CCC",
                          hover_color="#c0392b" if not is_self else "#CCC",
                          corner_radius=6, font=("Arial", 11),
                          state="normal" if not is_self else "disabled",
                          command=lambda d=data_snap: self._hapus_pengguna(d)).pack(
                              side="left")

    def _tambah_pengguna(self):
        DialogPengguna(self, on_save=self._render_tabel_pengguna)

    def _edit_pengguna(self, data: dict):
        DialogPengguna(self, on_save=self._setelah_edit, data_pengguna=data)

    def _setelah_edit(self):
        """Refresh tabel dan perbarui label profil aktif."""
        self._render_tabel_pengguna()
        user = database.current_user
        if user:
            self.lbl_nama_profil.configure(text=user["nama"])
            self.lbl_role_profil.configure(
                text=f"Role: {user['role']}  ·  Username: {user['username']}")

    def _hapus_pengguna(self, data: dict):
        nama = data["nama_lengkap"]
        if not messagebox.askyesno(
                "Konfirmasi Hapus",
                f"Hapus pengguna '{nama}' ({data['username']})?\n"
                "Tindakan ini tidak bisa dibatalkan.",
                parent=self):
            return
        ok, pesan = database.hapus_pengguna(data["id_pengguna"])
        if ok:
            messagebox.showinfo("Berhasil",
                                f"Pengguna '{nama}' berhasil dihapus.", parent=self)
            self._render_tabel_pengguna()
        else:
            messagebox.showerror("Gagal", pesan, parent=self)

    def _edit_profil_sendiri(self):
        """Buka dialog edit untuk pengguna yang sedang login."""
        user = database.current_user
        if not user:
            return
        pengguna_list = database.get_semua_pengguna()
        data = next((p for p in pengguna_list
                     if p["username"] == user["username"]), None)
        if data:
            DialogPengguna(self, on_save=self._setelah_edit, data_pengguna=data)