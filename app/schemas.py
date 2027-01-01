# Import BaseModel untuk mendefinisikan skema data Pydantic.
# Import Field untuk menambahkan tipe, nilai wajib, batas validasi, dan deskripsi
# pada setiap properti yang diterima atau dikembalikan oleh API.
from pydantic import BaseModel, Field


class HeatingOilFeatures(BaseModel):
    """
    Skema input untuk menghitung prediksi kebutuhan minyak pemanas.

    Setiap atribut mewakili satu fitur rumah yang akan dipakai sebagai data
    masukan model. Pydantic memvalidasi tipe dan rentang nilai otomatis saat
    permintaan dibuat dari skema ini.
    """

    # Tingkat insulasi rumah. Nilai wajib; hanya rentang 1 sampai 20 yang valid.
    Insulation: int = Field(..., ge=1, le=20, description="Level insulasi rumah")

    # Suhu rata-rata lingkungan atau rumah dalam bentuk bilangan desimal.
    # Field ini wajib diisi, tetapi tidak memiliki batas minimum atau maksimum.
    Temperature: float = Field(..., description="Suhu rata-rata")

    # Jumlah penghuni rumah. Nilai wajib dan harus bernilai 1 atau lebih.
    Num_Occupants: int = Field(..., ge=1, description="Jumlah penghuni")

    # Rata-rata usia penghuni rumah. Nilai wajib dan tidak boleh bernilai negatif.
    Avg_Age: float = Field(..., ge=0, description="Rata-rata usia penghuni")

    # Ukuran rumah dalam satuan yang digunakan oleh model. Nilai wajib dan
    # minimal bernilai 1.
    Home_Size: int = Field(..., ge=1, description="Ukuran rumah")


class PredictionResponse(BaseModel):
    """
    Skema output yang dikembalikan oleh endpoint prediksi.

    Kelas ini memastikan respons API berisi hasil prediksi serta identitas
    atau lokasi artefak model yang digunakan.
    """

    # Hasil prediksi kebutuhan minyak pemanas dalam bentuk bilangan desimal.
    heating_oil_prediction: float

    # Nama atau lokasi artefak model yang menghasilkan prediksi.
    model_artifact: str