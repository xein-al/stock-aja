import sqlite3
import datetime
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "stock_aja.db")

# ─────────────────────────────────────────
# USER YANG SEDANG LOGIN
# ─────────────────────────────────────────
current_user = None


# ─────────────────────────────────────────
# KONEKSI & INISIALISASI
# ─────────────────────────────────────────
def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_database():
    """Buat tabel dan isi data awal jika belum ada."""
    conn = _get_conn()
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS kategori_produk (
            id_kategori   INTEGER PRIMARY KEY AUTOINCREMENT,
            nama_kategori TEXT    NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS pengguna (
            id_pengguna  INTEGER PRIMARY KEY AUTOINCREMENT,
            username     TEXT    NOT NULL UNIQUE,
            nama_lengkap TEXT    NOT NULL,
            password     TEXT    NOT NULL,
            level        TEXT    NOT NULL DEFAULT 'kasir'
                         CHECK (level IN ('admin', 'kasir'))
        );

        CREATE TABLE IF NOT EXISTS produk (
            id_produk    INTEGER PRIMARY KEY AUTOINCREMENT,
            kode_barang  TEXT    NOT NULL UNIQUE,
            nama_produk  TEXT    NOT NULL,
            stok         INTEGER NOT NULL DEFAULT 0  CHECK (stok >= 0),
            harga        REAL    NOT NULL             CHECK (harga > 0),
            id_kategori  INTEGER NOT NULL,
            FOREIGN KEY (id_kategori) REFERENCES kategori_produk(id_kategori)
                ON DELETE RESTRICT ON UPDATE CASCADE
        );

        CREATE TABLE IF NOT EXISTS transaksi (
            id_transaksi INTEGER PRIMARY KEY AUTOINCREMENT,
            kode         TEXT    NOT NULL UNIQUE,
            tanggal      TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
            total_bayar  REAL    NOT NULL CHECK (total_bayar >= 0),
            kasir        TEXT    NOT NULL
        );

        CREATE TABLE IF NOT EXISTS detail_transaksi (
            id_detail    INTEGER PRIMARY KEY AUTOINCREMENT,
            id_transaksi INTEGER NOT NULL,
            kode_barang  TEXT    NOT NULL,
            nama_produk  TEXT    NOT NULL,
            harga        REAL    NOT NULL,
            jumlah       INTEGER NOT NULL CHECK (jumlah > 0),
            sub_total    REAL    NOT NULL,
            FOREIGN KEY (id_transaksi) REFERENCES transaksi(id_transaksi)
                ON DELETE CASCADE ON UPDATE CASCADE,
            UNIQUE (id_transaksi, kode_barang)
        );
    """)

    # ── Seed kategori ─────────────────────────────────────────────
    kategori_awal = ["Makanan", "Minuman", "Snack", "Kebersihan", "Umum"]
    for k in kategori_awal:
        cur.execute("INSERT OR IGNORE INTO kategori_produk (nama_kategori) VALUES (?)", (k,))

    # ── Seed pengguna ─────────────────────────────────────────────
    users_awal = [
        ("admin",  "Thariq Satria",  "admin123", "admin"),
        ("kasir1", "Budi Santoso",   "kasir123", "kasir"),
    ]
    for u in users_awal:
        cur.execute(
            "INSERT OR IGNORE INTO pengguna (username, nama_lengkap, password, level) VALUES (?,?,?,?)",
            u,
        )

    # ── Seed produk ───────────────────────────────────────────────
    produk_awal = [
        ("8999999002211", "Pepsodent 120gr",  121, 25000, "Kebersihan"),
        ("8886001100047", "Indomie Goreng",   300,  3500, "Makanan"),
        ("8991101440021", "Aqua 600ml",       200,  5000, "Minuman"),
        ("8998866600019", "Teh Botol Sosro",   85,  6000, "Minuman"),
        ("8993044900506", "Chitato Original",  45, 12000, "Snack"),
        ("8997000100014", "Sabun Lifebuoy",    60,  8000, "Kebersihan"),
    ]
    for kode_barang, nama, stok, harga, kat_nama in produk_awal:
        cur.execute(
            "SELECT id_kategori FROM kategori_produk WHERE nama_kategori = ?", (kat_nama,)
        )
        row = cur.fetchone()
        if row:
            cur.execute(
                "INSERT OR IGNORE INTO produk (kode_barang, nama_produk, stok, harga, id_kategori) "
                "VALUES (?,?,?,?,?)",
                (kode_barang, nama, stok, harga, row["id_kategori"]),
            )

    conn.commit()
    conn.close()


# ─────────────────────────────────────────
# PENGGUNA
# ─────────────────────────────────────────
def login(username: str, password: str) -> dict | None:
    """Return dict user jika kredensial valid, None jika gagal."""
    conn = _get_conn()
    row = conn.execute(
        "SELECT * FROM pengguna WHERE username = ? AND password = ?",
        (username, password),
    ).fetchone()
    conn.close()
    if row:
        return {
            "username": row["username"],
            "nama": row["nama_lengkap"],
            "role": row["level"].capitalize(),  # "admin" → "Admin"
        }
    return None


def get_semua_pengguna() -> list[dict]:
    conn = _get_conn()
    rows = conn.execute("SELECT * FROM pengguna ORDER BY id_pengguna").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def tambah_pengguna(username: str, nama_lengkap: str, password: str, level: str) -> tuple[bool, str]:
    """
    Tambah pengguna baru.
    Return (True, "") jika berhasil, (False, pesan_error) jika gagal.
    """
    username    = username.strip()
    nama_lengkap = nama_lengkap.strip()
    password    = password.strip()
    level       = level.strip().lower()

    if not username or not nama_lengkap or not password:
        return False, "Semua kolom wajib diisi."
    if level not in ("admin", "kasir"):
        return False, "Role harus 'admin' atau 'kasir'."

    try:
        conn = _get_conn()
        conn.execute(
            "INSERT INTO pengguna (username, nama_lengkap, password, level) VALUES (?,?,?,?)",
            (username, nama_lengkap, password, level),
        )
        conn.commit()
        conn.close()
        return True, ""
    except sqlite3.IntegrityError:
        return False, f"Username '{username}' sudah terdaftar."


def update_pengguna(id_pengguna: int, username: str, nama_lengkap: str,
                    password: str, level: str) -> tuple[bool, str]:
    """
    Update data pengguna.
    Return (True, "") jika berhasil, (False, pesan_error) jika gagal.
    """
    username     = username.strip()
    nama_lengkap = nama_lengkap.strip()
    password     = password.strip()
    level        = level.strip().lower()

    if not username or not nama_lengkap or not password:
        return False, "Semua kolom wajib diisi."
    if level not in ("admin", "kasir"):
        return False, "Role harus 'admin' atau 'kasir'."

    try:
        conn = _get_conn()
        conn.execute(
            """UPDATE pengguna
               SET username=?, nama_lengkap=?, password=?, level=?
               WHERE id_pengguna=?""",
            (username, nama_lengkap, password, level, id_pengguna),
        )
        conn.commit()
        conn.close()

        # Perbarui sesi jika yang diedit adalah pengguna yang sedang login
        global current_user
        if current_user and current_user.get("username") == current_user.get("username"):
            # Re-fetch untuk memastikan konsistensi
            conn2 = _get_conn()
            row = conn2.execute(
                "SELECT * FROM pengguna WHERE id_pengguna=?", (id_pengguna,)
            ).fetchone()
            conn2.close()
            if row and current_user["username"] == row["username"]:
                current_user["nama"] = row["nama_lengkap"]
                current_user["role"] = row["level"].capitalize()

        return True, ""
    except sqlite3.IntegrityError:
        return False, f"Username '{username}' sudah dipakai pengguna lain."


def hapus_pengguna(id_pengguna: int) -> tuple[bool, str]:
    """
    Hapus pengguna berdasarkan id_pengguna.
    Tidak boleh menghapus pengguna yang sedang login.
    Minimal harus ada 1 admin tersisa.
    """
    conn = _get_conn()
    row = conn.execute(
        "SELECT * FROM pengguna WHERE id_pengguna=?", (id_pengguna,)
    ).fetchone()

    if not row:
        conn.close()
        return False, "Pengguna tidak ditemukan."

    # Cegah hapus diri sendiri
    if current_user and row["username"] == current_user.get("username"):
        conn.close()
        return False, "Tidak dapat menghapus akun yang sedang aktif."

    # Cegah hapus admin terakhir
    if row["level"] == "admin":
        jml_admin = conn.execute(
            "SELECT COUNT(*) FROM pengguna WHERE level='admin'"
        ).fetchone()[0]
        if jml_admin <= 1:
            conn.close()
            return False, "Harus ada minimal satu akun Admin."

    conn.execute("DELETE FROM pengguna WHERE id_pengguna=?", (id_pengguna,))
    conn.commit()
    conn.close()
    return True, ""


def get_pengguna_by_id(id_pengguna: int) -> dict | None:
    conn = _get_conn()
    row = conn.execute(
        "SELECT * FROM pengguna WHERE id_pengguna=?", (id_pengguna,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


# ─────────────────────────────────────────
# KATEGORI
# ─────────────────────────────────────────
def get_semua_kategori() -> list[str]:
    conn = _get_conn()
    rows = conn.execute(
        "SELECT nama_kategori FROM kategori_produk ORDER BY nama_kategori"
    ).fetchall()
    conn.close()
    return [r["nama_kategori"] for r in rows]


def tambah_kategori(nama: str) -> bool:
    """
    Tambahkan kategori baru ke database.
    Return True jika berhasil, False jika sudah ada (UNIQUE constraint).
    """
    try:
        conn = _get_conn()
        conn.execute(
            "INSERT INTO kategori_produk (nama_kategori) VALUES (?)", (nama.strip(),)
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False


def edit_kategori(nama_lama: str, nama_baru: str) -> tuple[bool, str]:
    """
    Ubah nama kategori. Produk yang menggunakan kategori ini ikut terupdate
    karena relasi memakai id_kategori (ON UPDATE CASCADE).
    Return (True, "") jika berhasil, (False, pesan_error) jika gagal.
    """
    nama_baru = nama_baru.strip()
    if not nama_baru:
        return False, "Nama kategori tidak boleh kosong."
    if nama_baru == nama_lama:
        return False, "Nama baru sama dengan nama lama."
    try:
        conn = _get_conn()
        row = conn.execute(
            "SELECT id_kategori FROM kategori_produk WHERE nama_kategori = ?", (nama_lama,)
        ).fetchone()
        if not row:
            conn.close()
            return False, f"Kategori '{nama_lama}' tidak ditemukan."
        conn.execute(
            "UPDATE kategori_produk SET nama_kategori = ? WHERE nama_kategori = ?",
            (nama_baru, nama_lama),
        )
        conn.commit()
        conn.close()
        return True, ""
    except sqlite3.IntegrityError:
        return False, f"Kategori '{nama_baru}' sudah terdaftar."


def hapus_kategori(nama: str) -> tuple[bool, str]:
    """
    Hapus kategori. Tidak bisa dihapus jika masih ada produk yang memakai kategori ini.
    Return (True, "") jika berhasil, (False, pesan_error) jika gagal.
    """
    try:
        conn = _get_conn()
        row = conn.execute(
            "SELECT id_kategori FROM kategori_produk WHERE nama_kategori = ?", (nama,)
        ).fetchone()
        if not row:
            conn.close()
            return False, f"Kategori '{nama}' tidak ditemukan."
        id_kat = row["id_kategori"]
        jumlah_produk = conn.execute(
            "SELECT COUNT(*) FROM produk WHERE id_kategori = ?", (id_kat,)
        ).fetchone()[0]
        if jumlah_produk > 0:
            conn.close()
            return False, (
                f"Kategori '{nama}' masih dipakai oleh {jumlah_produk} produk.\n"
                "Pindahkan atau hapus produk tersebut terlebih dahulu."
            )
        conn.execute(
            "DELETE FROM kategori_produk WHERE id_kategori = ?", (id_kat,)
        )
        conn.commit()
        conn.close()
        return True, ""
    except Exception as e:
        return False, str(e)


# ─────────────────────────────────────────
# PRODUK / BARANG
# ─────────────────────────────────────────
def get_semua_produk(query: str = "") -> list[dict]:
    """Ambil semua produk; query opsional untuk filter nama/kode barang."""
    conn = _get_conn()
    sql = """
        SELECT p.kode_barang, p.nama_produk, p.stok, p.harga,
               k.nama_kategori AS kategori
        FROM produk p
        JOIN kategori_produk k ON p.id_kategori = k.id_kategori
        WHERE p.nama_produk LIKE ? OR p.kode_barang LIKE ?
        ORDER BY p.nama_produk
    """
    pattern = f"%{query}%"
    rows = conn.execute(sql, (pattern, pattern)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_produk_by_kode(kode_barang: str) -> dict | None:
    conn = _get_conn()
    row = conn.execute(
        """SELECT p.kode_barang, p.nama_produk, p.stok, p.harga,
                  k.nama_kategori AS kategori
           FROM produk p
           JOIN kategori_produk k ON p.id_kategori = k.id_kategori
           WHERE p.kode_barang = ?""",
        (kode_barang,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def simpan_produk(kode_barang: str, nama: str, harga: int, stok: int, kategori: str,
                  kode_lama: str = None):
    """Insert atau update produk. Jika kode_lama ada dan berbeda, hapus lama dulu."""
    conn = _get_conn()

    conn.execute(
        "INSERT OR IGNORE INTO kategori_produk (nama_kategori) VALUES (?)", (kategori,)
    )
    id_kat = conn.execute(
        "SELECT id_kategori FROM kategori_produk WHERE nama_kategori = ?", (kategori,)
    ).fetchone()["id_kategori"]

    if kode_lama and kode_lama != kode_barang:
        conn.execute("DELETE FROM produk WHERE kode_barang = ?", (kode_lama,))

    conn.execute(
        """INSERT INTO produk (kode_barang, nama_produk, stok, harga, id_kategori)
           VALUES (?,?,?,?,?)
           ON CONFLICT(kode_barang) DO UPDATE SET
               nama_produk = excluded.nama_produk,
               stok        = excluded.stok,
               harga       = excluded.harga,
               id_kategori = excluded.id_kategori""",
        (kode_barang, nama, stok, harga, id_kat),
    )
    conn.commit()
    conn.close()


def hapus_produk(kode_barang: str):
    conn = _get_conn()
    conn.execute("DELETE FROM produk WHERE kode_barang = ?", (kode_barang,))
    conn.commit()
    conn.close()


def kurangi_stok(kode_barang: str, jumlah: int):
    conn = _get_conn()
    conn.execute(
        "UPDATE produk SET stok = stok - ? WHERE kode_barang = ?", (jumlah, kode_barang)
    )
    conn.commit()
    conn.close()


# ─────────────────────────────────────────
# TRANSAKSI
# ─────────────────────────────────────────
def tambah_transaksi(items: list, total: int, kasir: str) -> str:
    """
    items = [{"kode_barang":..., "nama":..., "harga":..., "jumlah":..., "subtotal":...}, ...]
    """
    conn = _get_conn()
    jumlah_trx = conn.execute("SELECT COUNT(*) FROM transaksi").fetchone()[0]
    kode = f"TRX{jumlah_trx + 1:04d}"
    tanggal = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")

    cur = conn.cursor()
    cur.execute(
        "INSERT INTO transaksi (kode, tanggal, total_bayar, kasir) VALUES (?,?,?,?)",
        (kode, tanggal, total, kasir),
    )
    id_trx = cur.lastrowid

    for item in items:
        cur.execute(
            """INSERT INTO detail_transaksi
               (id_transaksi, kode_barang, nama_produk, harga, jumlah, sub_total)
               VALUES (?,?,?,?,?,?)""",
            (id_trx, item["kode_barang"], item["nama"],
             item["harga"], item["jumlah"], item["subtotal"]),
        )

    conn.commit()
    conn.close()
    return kode


def get_semua_transaksi() -> list[dict]:
    conn = _get_conn()
    rows = conn.execute(
        """SELECT t.kode AS id, t.tanggal, t.kasir, t.total_bayar AS total,
                  (SELECT COUNT(*) FROM detail_transaksi d WHERE d.id_transaksi = t.id_transaksi)
                  AS jumlah_item
           FROM transaksi t
           ORDER BY t.id_transaksi DESC"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def hapus_transaksi(kode: str) -> tuple[bool, str]:
    """
    Hapus transaksi beserta detail-nya berdasarkan kode (misal 'TRX0001').
    detail_transaksi ikut terhapus otomatis karena ON DELETE CASCADE.
    Return (True, "") jika berhasil, (False, pesan_error) jika gagal.
    """
    try:
        conn = _get_conn()
        row = conn.execute(
            "SELECT id_transaksi FROM transaksi WHERE kode = ?", (kode,)
        ).fetchone()
        if not row:
            conn.close()
            return False, f"Transaksi '{kode}' tidak ditemukan."
        conn.execute("DELETE FROM transaksi WHERE kode = ?", (kode,))
        conn.commit()
        conn.close()
        return True, ""
    except Exception as e:
        return False, str(e)


# ─────────────────────────────────────────
# STATISTIK DASHBOARD
# ─────────────────────────────────────────
def get_statistik() -> tuple:
    conn = _get_conn()
    total_produk  = conn.execute("SELECT COUNT(*) FROM produk").fetchone()[0]
    stok_menipis  = conn.execute("SELECT COUNT(*) FROM produk WHERE stok < 20").fetchone()[0]
    total_trx     = conn.execute("SELECT COUNT(*) FROM transaksi").fetchone()[0]
    pendapatan    = conn.execute(
        "SELECT COALESCE(SUM(total_bayar), 0) FROM transaksi"
    ).fetchone()[0]
    conn.close()
    return total_produk, stok_menipis, total_trx, int(pendapatan)


def get_produk_menipis() -> list[dict]:
    conn = _get_conn()
    rows = conn.execute(
        """SELECT p.kode_barang, p.nama_produk, p.stok, k.nama_kategori AS kategori
           FROM produk p
           JOIN kategori_produk k ON p.id_kategori = k.id_kategori
           WHERE p.stok < 20
           ORDER BY p.stok"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]




# Jalankan inisialisasi saat modul di-import
init_database()