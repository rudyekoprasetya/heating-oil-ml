# Import asynccontextmanager untuk menjalankan proses setup dan cleanup aplikasi
# secara otomatis ketika server FastAPI dimulai dan dihentikan.
from contextlib import asynccontextmanager
# Import Path untuk menangani lokasi file artefak model dengan API path yang aman.
from pathlib import Path
# Import pickle untuk memuat objek model Python yang telah disimpan sebelumnya.
import pickle
# Import FastAPI untuk membangun API dan HTTPException untuk mengirim error HTTP.
from fastapi import FastAPI, HTTPException
# Import NumPy untuk mengubah dan mengambil nilai prediksi menjadi bentuk numerik.
import numpy as np
# Import Table dari Orange agar data input dapat diproses oleh model Orange.
from Orange.data import Table
# Import skema Pydantic untuk memvalidasi data input dan membentuk respons output.
from app.schemas import HeatingOilFeatures, PredictionResponse

# Lokasi artefak model relatif terhadap working directory aplikasi.
MODEL_PATH = Path("artifacts/model_linier_oil.pkcls")
# Urutan fitur harus sama persis dengan urutan yang digunakan saat model dilatih.
FEATURE_ORDER = ["Insulation", "Temperature", "Num_Occupants", "Avg_Age", "Home_Size"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Mengelola siklus hidup aplikasi FastAPI.

    Fungsi ini dijalankan saat aplikasi mulai aktif untuk memuat model ke
    app.state, kemudian dijalankan kembali saat aplikasi dimuat ke kondisi
    shutdown untuk melepas referensi model dari memori.
    """

    # Validasi lokasi artefak sebelum server menerima permintaan prediksi.
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Artefak tidak ditemukan: {MODEL_PATH}")

    # Buka artefak dalam mode biner dan deserialisasikan menjadi objek model.
    with MODEL_PATH.open("rb") as f:
        app.state.model = pickle.load(f)

    # yield menandakan aplikasi siap melayani permintaan. Selama periode ini,
    # model tersedia melalui app.state.model.
    yield

    # Jalankan cleanup saat aplikasi berhenti dan lepaskan model dari state.
    app.state.model = None


def extract_scalar_prediction(pred: Any) -> float:
    """
    Mengekstrak satu nilai prediksi numerik dari output model Orange.

    Output model dapat berbentuk NumPy scalar atau array dengan satu atau lebih
    elemen. Fungsi ini mengubahnya menjadi array NumPy, mengambil elemen pertama
    untuk prediksi tunggal, lalu mengonversinya menjadi tipe float Python.
    """

    # Normalisasi tipe output apa pun dari model menjadi array NumPy.
    arr = np.asarray(pred)

    # Output scalar tidak memiliki dimensi; item() langsung mengembalikan nilainya.
    if arr.ndim == 0:
        return float(arr.item())

    # Untuk array, ratakan struktur menjadi satu dimensi lalu ambil prediksi
    # pertama. Pola ini diasumsikan untuk endpoint yang memproses satu baris data.
    return float(np.ravel(arr)[0])


# Membuat instance FastAPI; lifespan memastikan model dimuat sebelum API aktif
# dan dibersihkan ketika aplikasi berhenti.
app = FastAPI(title="Heating Oil API (Orange .pkcls)", version="1.0.0", lifespan=lifespan)


@app.post("/predict", response_model=PredictionResponse)
def predict_heating_oil(payload: HeatingOilFeatures):
    """
    Menangani permintaan prediksi kebutuhan minyak pemanas.

    Fungsi menerima data rumah yang telah divalidasi oleh skema
    HeatingOilFeatures, mengubahnya menjadi format Table milik Orange,
    menjalankan inferensi model, dan mengembalikan hasil dalam format
    PredictionResponse.
    """

    # Ambil model yang disimpan aplikasi saat lifecycle startup berhasil dijalankan.
    model = app.state.model

    # Jika model belum termuat, hentikan permintaan dengan status 503.
    if model is None:
        raise HTTPException(status_code=503, detail="Model belum termuat.")

    # Ambil domain model sebagai acuan nama dan jumlah variabel target.
    domain = model.domain

    # Susun fitur berdasarkan FEATURE_ORDER agar urutan kolom sesuai data training.
    # dtype=float memastikan seluruh nilai menjadi numerik untuk input Orange.
    x = np.array([[getattr(payload, col) for col in FEATURE_ORDER]], dtype=float)

    # Buat matriks nilai target dummy karena API inference ini memerlukan format
    # Table.from_numpy, meskipun prediksi hanya membutuhkan fitur pada X.
    y_dummy = np.zeros((1, len(domain.class_vars)), dtype=float)

    # Gabungkan domain, fitur X, dan placeholder Y menjadi satu tabel Orange.
    table = Table.from_numpy(domain, X=x, Y=y_dummy)

    try:
        # Jalankan model pada satu baris data dan ekstrak nilai prediksi tunggal.
        pred = model(table)
        value = extract_scalar_prediction(pred)
    except Exception as exc:
        # Konversi kegagalan inferensi menjadi respons HTTP 400 yang informatif.
        raise HTTPException(status_code=400, detail=f"Gagal inferensi Orange: {exc}") from exc

    # Bentuk dan kembalikan respons yang sudah sesuai skema PredictionResponse.
    return PredictionResponse(
        heating_oil_prediction=value,
        model_artifact=str(MODEL_PATH),
    )