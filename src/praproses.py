"""Penyusunan model P1. Penskala berada DI DALAM pipeline, sehingga rata-rata dan
simpangan baku selalu dihitung ulang hanya dari data yang diberikan ke fit()."""
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def buat_model(nama, hiper, cfg):
    if nama == "regresi_logistik":
        m = LogisticRegression(C=hiper["C"], max_iter=cfg["max_iter"])
    elif nama == "mlp_kecil":
        m = MLPClassifier(hidden_layer_sizes=(hiper["neuron"],), alpha=hiper["alpha"],
                          activation="relu", solver="lbfgs",
                          max_iter=cfg["max_iter"], random_state=cfg["seed"])
    else:
        raise ValueError(f"Model tidak dikenal: {nama}")
    return Pipeline([("penskala", StandardScaler()), ("model", m)])


def perkiraan_byte(nama, hiper, n_fitur, n_kelas):
    """Perkiraan ukuran di papan: bobot int8, bias f32, rerata dan skala fitur f32."""
    penskala = 2 * n_fitur * 4
    if nama == "regresi_logistik":
        return n_fitur * n_kelas + 4 * n_kelas + penskala
    h = hiper["neuron"]
    return n_fitur * h + h * n_kelas + 4 * (h + n_kelas) + penskala
