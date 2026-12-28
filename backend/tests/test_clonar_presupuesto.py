"""Tests para clonar un presupuesto a otro año (crear año siguiente)."""

from app.models.presupuesto import (
    CategoriaPresupuesto, NombreCategoria, Presupuesto, RubroPresupuesto, ValorMensual,
)
from app.models.transferencia import CuentaFinanciera, PlanTransferencia, TipoCuenta
from app.models.usuario import Moneda


def _presupuesto_origen(db, cliente_id, anio=2026):
    pres = Presupuesto(cliente_id=cliente_id, anio=anio, moneda=Moneda.CRC)
    db.add(pres); db.flush()
    cat = CategoriaPresupuesto(presupuesto_id=pres.id, nombre=NombreCategoria.VIVIENDA, orden=0)
    db.add(cat); db.flush()
    alquiler = RubroPresupuesto(categoria_id=cat.id, nombre="Alquiler", orden=0)
    prestamo = RubroPresupuesto(categoria_id=cat.id, nombre="Préstamo pagado", orden=1, oculto=True)
    db.add_all([alquiler, prestamo]); db.flush()
    db.add(ValorMensual(rubro_id=alquiler.id, mes=1, presupuestado=200000, ejecutado=195000))
    db.flush()
    return pres, alquiler, prestamo


def _buscar_rubro(data, nombre):
    for cat in data["categorias"]:
        for r in cat["rubros"]:
            if r["nombre"] == nombre:
                return r
    return None


class TestClonarPresupuesto:
    def test_clona_estructura_y_oculto(self, client, db, cliente, asesor_headers):
        _presupuesto_origen(db, cliente.id, 2026)
        r = client.post(f"/presupuesto/{cliente.id}/2026/clonar-a/2027", json={}, headers=asesor_headers)
        assert r.status_code == 201
        data = r.json()
        assert data["anio"] == 2027
        alquiler = _buscar_rubro(data, "Alquiler")
        prestamo = _buscar_rubro(data, "Préstamo pagado")
        assert alquiler is not None and alquiler["oculto"] is False
        # El rubro oculto se mantiene oculto en el año nuevo
        assert prestamo is not None and prestamo["oculto"] is True

    def test_copia_montos_pero_no_ejecutado(self, client, db, cliente, asesor_headers):
        _presupuesto_origen(db, cliente.id, 2026)
        r = client.post(f"/presupuesto/{cliente.id}/2026/clonar-a/2027",
                        json={"copiar_montos": True}, headers=asesor_headers)
        alquiler = _buscar_rubro(r.json(), "Alquiler")
        enero = next(v for v in alquiler["valores"] if v["mes"] == 1)
        assert enero["presupuestado"] == 200000
        assert enero["ejecutado"] is None  # el ejecutado nunca se copia

    def test_sin_copiar_montos(self, client, db, cliente, asesor_headers):
        _presupuesto_origen(db, cliente.id, 2026)
        r = client.post(f"/presupuesto/{cliente.id}/2026/clonar-a/2027",
                        json={"copiar_montos": False}, headers=asesor_headers)
        alquiler = _buscar_rubro(r.json(), "Alquiler")
        assert alquiler["valores"] == []

    def test_clonar_con_prediccion(self, client, db, cliente, asesor_headers):
        # 2026 tiene ejecutado (195000 en enero) → la predicción proyecta ese valor.
        _presupuesto_origen(db, cliente.id, 2026)
        r = client.post(f"/presupuesto/{cliente.id}/2026/clonar-a/2027",
                        json={"usar_prediccion": True}, headers=asesor_headers)
        assert r.status_code == 201
        alquiler = _buscar_rubro(r.json(), "Alquiler")
        # Proyecta los 12 meses con el valor del modelo, y nunca copia ejecutado.
        assert len(alquiler["valores"]) == 12
        assert all(v["presupuestado"] == 195000 for v in alquiler["valores"])
        assert all(v["ejecutado"] is None for v in alquiler["valores"])

    def test_clona_ruteo_de_transferencias(self, client, db, cliente, asesor_headers):
        _, alquiler, _ = _presupuesto_origen(db, cliente.id, 2026)
        origen = CuentaFinanciera(cliente_id=cliente.id, nombre="BCR Caro", tipo=TipoCuenta.CORRIENTE)
        destino = CuentaFinanciera(cliente_id=cliente.id, nombre="Pago Directo", tipo=TipoCuenta.PAGO_DIRECTO)
        db.add_all([origen, destino]); db.flush()
        db.add(PlanTransferencia(
            rubro_id=alquiler.id, cuenta_origen_id=origen.id, cuenta_destino_id=destino.id,
            dia_pago=5, cuenta_como_gasto=True,
        ))
        db.flush()

        client.post(f"/presupuesto/{cliente.id}/2026/clonar-a/2027", json={}, headers=asesor_headers)
        # El rubro clonado de 2027 debe aparecer ruteado en el checklist de enero
        filas = client.get(f"/transferencias/{cliente.id}/2027/1", headers=asesor_headers).json()
        assert len(filas) == 1
        assert filas[0]["cuenta_origen_nombre"] == "BCR Caro"
        assert filas[0]["cuenta_destino_nombre"] == "Pago Directo"
        assert filas[0]["dia_pago"] == 5
        assert filas[0]["cuenta_como_gasto"] is True

    def test_destino_existente_409(self, client, db, cliente, asesor_headers):
        _presupuesto_origen(db, cliente.id, 2026)
        db.add(Presupuesto(cliente_id=cliente.id, anio=2027, moneda=Moneda.CRC)); db.flush()
        r = client.post(f"/presupuesto/{cliente.id}/2026/clonar-a/2027", json={}, headers=asesor_headers)
        assert r.status_code == 409

    def test_origen_inexistente_404(self, client, cliente, asesor_headers):
        r = client.post(f"/presupuesto/{cliente.id}/2099/clonar-a/2100", json={}, headers=asesor_headers)
        assert r.status_code == 404

    def test_otro_asesor_403(self, client, db, cliente, otro_asesor_headers):
        _presupuesto_origen(db, cliente.id, 2026)
        r = client.post(f"/presupuesto/{cliente.id}/2026/clonar-a/2027", json={}, headers=otro_asesor_headers)
        assert r.status_code == 403
