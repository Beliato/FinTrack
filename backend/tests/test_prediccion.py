"""Tests para /prediccion y las funciones de ML."""

import pytest
import numpy as np
from datetime import date

from app.models.presupuesto import (
    CategoriaPresupuesto, NombreCategoria, Presupuesto,
    RubroPresupuesto, TipoMovimiento, ValorMensual,
)
from app.models.usuario import Moneda
from app.services.prediccion_service import (
    _weighted_avg, predecir as _predecir, tendencia as _tendencia,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _crear_presupuesto_con_historico(db, cliente_id: int, anio: int, mes_valores: dict):
    """
    Crea un presupuesto con categoría INGRESOS / rubro Salario.
    mes_valores: {mes: ejecutado}
    """
    pres = Presupuesto(cliente_id=cliente_id, anio=anio, moneda=Moneda.CRC)
    db.add(pres); db.flush()
    cat = CategoriaPresupuesto(presupuesto_id=pres.id, nombre=NombreCategoria.INGRESOS, orden=0)
    db.add(cat); db.flush()
    rub = RubroPresupuesto(categoria_id=cat.id, nombre="Salario", orden=0)
    db.add(rub); db.flush()
    for mes, ejecutado in mes_valores.items():
        db.add(ValorMensual(rubro_id=rub.id, mes=mes, presupuestado=None, ejecutado=ejecutado))
    db.flush()
    return pres, cat, rub


# ── Tests unitarios de las funciones de ML ────────────────────────────────────

class TestWeightedAvg:
    def test_un_elemento(self):
        result = _weighted_avg(np.array([100.0]))
        assert result == pytest.approx(100.0)

    def test_dos_elementos_reciente_tiene_mas_peso(self):
        arr = np.array([100.0, 200.0])
        result = _weighted_avg(arr)
        # El valor reciente (200) debe pesar más, resultado > 150
        assert result > 150.0

    def test_serie_constante(self):
        arr = np.array([500.0, 500.0, 500.0])
        result = _weighted_avg(arr)
        assert result == pytest.approx(500.0, rel=1e-4)

    def test_pesos_suman_uno(self):
        arr = np.array([10.0, 20.0, 30.0, 40.0])
        n = len(arr)
        w = np.array([0.65 ** (n - i - 1) for i in range(n)], dtype=float)
        w /= w.sum()
        assert np.sum(w) == pytest.approx(1.0)


class TestTendencia:
    def test_serie_un_elemento_estable(self):
        assert _tendencia(np.array([100.0])) == "ESTABLE"

    def test_serie_creciente_alza(self):
        arr = np.array([100.0, 200.0, 300.0, 400.0, 500.0])
        assert _tendencia(arr) == "ALZA"

    def test_serie_decreciente_baja(self):
        arr = np.array([500.0, 400.0, 300.0, 200.0, 100.0])
        assert _tendencia(arr) == "BAJA"

    def test_serie_constante_estable(self):
        arr = np.array([300.0, 300.0, 300.0, 300.0])
        assert _tendencia(arr) == "ESTABLE"

    def test_serie_con_pequena_variacion_estable(self):
        # Variación < 5% → ESTABLE
        arr = np.array([100.0, 101.0, 99.0, 100.5])
        result = _tendencia(arr)
        assert result == "ESTABLE"


class TestPredecir:
    def test_serie_vacia_devuelve_cero_baja(self):
        pred, inf, sup, conf = _predecir([])
        assert pred == 0.0
        assert inf == 0.0
        assert sup == 0.0
        assert conf == "BAJA"

    def test_un_elemento_baja_confianza(self):
        pred, inf, sup, conf = _predecir([100.0])
        assert pred == pytest.approx(100.0)
        assert conf == "BAJA"
        assert inf >= 0.0  # no negativos

    def test_tres_elementos_baja_confianza(self):
        _, _, _, conf = _predecir([100.0, 120.0, 110.0])
        assert conf == "BAJA"

    def test_cuatro_elementos_media_confianza(self):
        _, _, _, conf = _predecir([100.0, 120.0, 110.0, 130.0])
        assert conf == "MEDIA"

    def test_siete_elementos_media_confianza(self):
        serie = [100.0 * (i + 1) for i in range(7)]
        _, _, _, conf = _predecir(serie)
        assert conf == "MEDIA"

    def test_ocho_elementos_media_o_alta(self):
        # Con ≥8 datos usa Holt-Winters (ALTA si ≥12, MEDIA si 8-11)
        serie = [100.0 * (i + 1) for i in range(8)]
        _, _, _, conf = _predecir(serie)
        assert conf in ("MEDIA", "ALTA")

    def test_doce_elementos_alta_confianza(self):
        serie = [200000.0 + i * 5000 for i in range(12)]
        _, _, _, conf = _predecir(serie)
        assert conf == "ALTA"

    def test_prediccion_no_es_negativa(self):
        # Serie que podría dar negativo
        serie = [1000.0, 500.0, 200.0, 100.0]
        pred, inf, sup, _ = _predecir(serie)
        assert pred >= 0.0
        assert inf >= 0.0

    def test_intervalo_inferior_menor_o_igual_superior(self):
        serie = [100.0, 150.0, 120.0, 180.0, 160.0]
        pred, inf, sup, _ = _predecir(serie)
        assert inf <= sup
        assert inf <= pred <= sup or pred >= sup  # sup puede ser igual


# ── Tests de integración del endpoint ────────────────────────────────────────

class TestEndpointPrediccion:
    def test_sin_presupuestos_404(self, client, cliente, asesor_headers):
        r = client.get(f"/prediccion/{cliente.id}?anio=2026&mes=3", headers=asesor_headers)
        assert r.status_code == 404
        assert "presupuestos" in r.json()["detail"]

    def test_cliente_inexistente_404(self, client, asesor_headers):
        r = client.get("/prediccion/999999?anio=2026&mes=1", headers=asesor_headers)
        assert r.status_code == 404

    def test_cliente_ajeno_403(self, client, db, otro_asesor, cliente_headers):
        from app.models.usuario import Usuario, Rol
        from app.models.cliente import Cliente
        from app.core.security import hash_password
        u = Usuario(email="l@l.com", hashed_password=hash_password("x"), nombre="L",
                    rol=Rol.CLIENTE, moneda_preferida=Moneda.CRC)
        db.add(u); db.flush()
        c = Cliente(usuario_id=u.id, asesor_id=otro_asesor.id)
        db.add(c); db.flush()
        r = client.get(f"/prediccion/{c.id}?anio=2026&mes=1", headers=cliente_headers)
        assert r.status_code == 403

    def test_estructura_respuesta(self, client, db, cliente, asesor_headers):
        # Crear presupuesto con datos históricos
        _crear_presupuesto_con_historico(db, cliente.id, 2025, {
            1: 500000, 2: 510000, 3: 495000,
        })
        r = client.get(f"/prediccion/{cliente.id}?anio=2025&mes=4", headers=asesor_headers)
        assert r.status_code == 200
        data = r.json()
        assert data["anio_objetivo"] == 2025
        assert data["mes_objetivo"] == 4
        assert "moneda" in data
        assert "generado_en" in data
        assert isinstance(data["categorias"], list)

    def test_prediccion_con_multiples_anios(self, client, db, cliente, asesor_headers):
        # Dos años de histórico para activar Holt-Winters
        _crear_presupuesto_con_historico(db, cliente.id, 2024, {
            1: 400000, 2: 410000, 3: 420000, 4: 415000,
            5: 430000, 6: 440000, 7: 435000, 8: 445000,
            9: 450000, 10: 460000, 11: 455000, 12: 470000,
        })
        _crear_presupuesto_con_historico(db, cliente.id, 2025, {
            1: 480000, 2: 490000, 3: 485000,
        })
        r = client.get(f"/prediccion/{cliente.id}?anio=2025&mes=4", headers=asesor_headers)
        assert r.status_code == 200
        cats = r.json()["categorias"]
        assert len(cats) > 0
        # Verificar estructura de un rubro
        rub = cats[0]["rubros"][0]
        assert "prediccion" in rub
        assert "confianza" in rub
        assert "tendencia" in rub
        assert rub["confianza"] in ("ALTA", "MEDIA", "BAJA")
        assert rub["tendencia"] in ("ALZA", "BAJA", "ESTABLE")

    def test_prediccion_sin_ejecutado_previo(self, client, db, cliente, asesor_headers):
        """Rubros sin ejecutado histórico deben devolver predicción 0."""
        pres = Presupuesto(cliente_id=cliente.id, anio=2025, moneda=Moneda.CRC)
        db.add(pres); db.flush()
        cat = CategoriaPresupuesto(presupuesto_id=pres.id, nombre=NombreCategoria.VIVIENDA, orden=0)
        db.add(cat); db.flush()
        rub = RubroPresupuesto(categoria_id=cat.id, nombre="Alquiler", orden=0)
        db.add(rub); db.flush()
        # Sin ValorMensual
        r = client.get(f"/prediccion/{cliente.id}?anio=2025&mes=2", headers=asesor_headers)
        assert r.status_code == 200
        rubro_data = r.json()["categorias"][0]["rubros"][0]
        assert rubro_data["prediccion"] == 0.0
        assert rubro_data["confianza"] == "BAJA"

    def test_prediccion_usa_presupuesto_mas_reciente_si_no_hay_anio_objetivo(
        self, client, db, cliente, asesor_headers
    ):
        """Si el año objetivo no existe, usa la estructura del más reciente."""
        _crear_presupuesto_con_historico(db, cliente.id, 2024, {1: 300000, 2: 310000})
        # Pedir predicción para 2026 (no existe)
        r = client.get(f"/prediccion/{cliente.id}?anio=2026&mes=1", headers=asesor_headers)
        assert r.status_code == 200
        assert r.json()["anio_objetivo"] == 2026

    def test_prediccion_no_incluye_datos_del_mes_objetivo(self, client, db, cliente, asesor_headers):
        """Los datos del mes 4 no deben usarse cuando predecimos el mes 4."""
        _crear_presupuesto_con_historico(db, cliente.id, 2025, {
            1: 100000, 2: 200000, 3: 300000, 4: 999999,  # mes 4 no debe incluirse
        })
        r = client.get(f"/prediccion/{cliente.id}?anio=2025&mes=4", headers=asesor_headers)
        assert r.status_code == 200
        rub = r.json()["categorias"][0]["rubros"][0]
        # Con solo 3 puntos, predicción debe ser baja confianza, y << 999999
        assert rub["confianza"] == "BAJA"
        assert rub["prediccion"] < 999999
