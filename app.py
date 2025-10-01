from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
import re
from datetime import datetime

app = Flask(__name__)
app.secret_key = "dev"  # flash messages

PEMESANAN = []

HARGA_MAP = {"Standar": 500_000, "Deluxe": 1_000_000, "Family": 2_000_000}

def compute_total(harga: int, durasi: int, breakfast: bool) -> int:
    subtotal = harga * durasi
    if durasi > 3:
        subtotal = int(round(subtotal * 0.9))
    if breakfast:
        subtotal += 80_000
    return subtotal

def validate_form(data):
    errors = {}
    # NIK
    nik = (data.get("no_identitas") or "").strip()
    if not re.fullmatch(r"\d{16}", nik):
        errors["no_identitas"] = "Nomor Identitas harus 16 digit"
    # Nama
    nama = (data.get("nama") or "").strip()
    if not nama:
        errors["nama"] = "Nama wajib diisi"
    # Gender
    gender = (data.get("gender") or "").strip().upper()
    if gender not in ("L", "P"):
        errors["gender"] = "Pilih L atau P"
    # Tipe kamar
    tipe = (data.get("tipe_kamar") or "Standar").strip().capitalize()
    if tipe not in HARGA_MAP:
        errors["tipe_kamar"] = "Tipe kamar tidak valid"
    # Tanggal
    tgl = (data.get("tanggal") or "").strip()
    try:
        try:
            datetime.strptime(tgl, "%Y-%m-%d")
        except ValueError:
            datetime.strptime(tgl, "%d/%m/%Y")
    except Exception:
        errors["tanggal"] = "Format tanggal harus yyyy-mm-dd atau dd/mm/yyyy"
    # Durasi
    durasi_str = (data.get("durasi") or "").strip()
    if not durasi_str.isdigit() or int(durasi_str) <= 0:
        errors["durasi"] = "Durasi harus angka > 0"
    return errors

def rupiah(n: int) -> str:
    return "Rp " + f"{int(n):,}".replace(",", ".")

@app.get("/")
def home():
    return redirect(url_for("produk"))

@app.get("/produk")
def produk():
    return render_template("produk.html")

@app.get("/harga")
def harga():
    return render_template("harga.html", harga_map=HARGA_MAP)

@app.get("/tentang")
def tentang():
    return render_template("tentang.html")

@app.get("/pemesanan")
def pemesanan():
    return render_template("index.html", pemesanan=PEMESANAN, harga_map=HARGA_MAP)


@app.post("/api/hitung")
def api_hitung():
    try:
        data = request.get_json(force=True)
    except Exception:
        data = request.form
    tipe = (str(data.get("tipe_kamar") or "Standar")).capitalize()
    harga = HARGA_MAP.get(tipe, 0)
    try:
        durasi = int(data.get("durasi") or 0)
    except Exception:
        durasi = 0
    breakfast = str(data.get("breakfast") or "false").lower() in ("1","true","on","y","ya")
    total = compute_total(harga, durasi, breakfast)
    return jsonify({"total": total, "total_rp": rupiah(total)})

@app.post("/simpan")
def simpan():
    data = request.form.to_dict()
    errors = validate_form(data)
    if errors:
        for _, v in errors.items():
            flash(v, "error")
        return redirect(url_for("pemesanan"))
    tipe = data["tipe_kamar"].capitalize()
    harga = HARGA_MAP[tipe]
    durasi = int(data["durasi"])
    breakfast = ("breakfast" in data) and (data["breakfast"] in ("on","true","1","Y","y"))
    total = compute_total(harga, durasi, breakfast)

    entry = {
        "nama": data["nama"].strip(),
        "gender": data["gender"].upper(),
        "no_identitas": data["no_identitas"],
        "tipe_kamar": tipe,
        "harga": harga,
        "tanggal": data["tanggal"],
        "durasi": durasi,
        "breakfast": breakfast,
        "total": total,
    }
    PEMESANAN.append(entry)
    flash("Data pemesanan tersimpan.", "ok")
    return redirect(url_for("pemesanan"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=7860, debug=True)