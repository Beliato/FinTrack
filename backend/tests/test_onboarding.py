"""Tests para el onboarding del primer mes (POST /presupuesto/.../onboarding)."""


class TestOnboarding:
    BODY = {
        "moneda": "CRC",
        "mes_inicio": 6,
        "ingresos": [
            {"categoria": "INGRESOS", "nombre": "Salario principal", "monto": 500000},
        ],
        "gastos_fijos": [
            {"categoria": "VIVIENDA", "nombre": "Alquiler / hipoteca", "monto": 200000},
            {"categoria": "SERVICIOS", "nombre": "Cuota del gimnasio", "monto": 15000},
            {"categoria": "ALIMENTACION", "nombre": "Supermercado", "monto": 0},
        ],
    }

    def _valores(self, data, cat, rubro):
        for c in data["categorias"]:
            if c["nombre"] != cat:
                continue
            for r in c["rubros"]:
                if r["nombre"] == rubro:
                    return r["valores"]
        return None

    def test_crea_presupuesto_con_montos(self, client, cliente, asesor_headers):
        r = client.post(f"/presupuesto/{cliente.id}/2026/onboarding", json=self.BODY, headers=asesor_headers)
        assert r.status_code == 201
        data = r.json()
        # Plantilla completa (13 categorias)
        assert len(data["categorias"]) == 13
        # Salario: presupuestado de junio a diciembre (7 meses)
        vals = self._valores(data, "INGRESOS", "Salario principal")
        assert len(vals) == 7
        assert all(v["presupuestado"] == 500000 for v in vals)
        assert {v["mes"] for v in vals} == set(range(6, 13))

    def test_rubro_custom_se_crea_en_su_categoria(self, client, cliente, asesor_headers):
        r = client.post(f"/presupuesto/{cliente.id}/2026/onboarding", json=self.BODY, headers=asesor_headers)
        vals = self._valores(r.json(), "SERVICIOS", "Cuota del gimnasio")
        assert vals is not None
        assert all(v["presupuestado"] == 15000 for v in vals)

    def test_monto_cero_no_genera_valores(self, client, cliente, asesor_headers):
        r = client.post(f"/presupuesto/{cliente.id}/2026/onboarding", json=self.BODY, headers=asesor_headers)
        vals = self._valores(r.json(), "ALIMENTACION", "Supermercado")
        assert vals == []

    def test_duplicado_409(self, client, cliente, asesor_headers):
        r1 = client.post(f"/presupuesto/{cliente.id}/2026/onboarding", json=self.BODY, headers=asesor_headers)
        assert r1.status_code == 201
        r2 = client.post(f"/presupuesto/{cliente.id}/2026/onboarding", json=self.BODY, headers=asesor_headers)
        assert r2.status_code == 409

    def test_entradas_repetidas_se_acumulan(self, client, cliente, asesor_headers):
        body = {
            "moneda": "CRC",
            "mes_inicio": 12,
            "ingresos": [
                {"categoria": "INGRESOS", "nombre": "Salario principal", "monto": 100000},
                {"categoria": "INGRESOS", "nombre": "Salario principal", "monto": 50000},
            ],
            "gastos_fijos": [],
        }
        r = client.post(f"/presupuesto/{cliente.id}/2026/onboarding", json=body, headers=asesor_headers)
        assert r.status_code == 201
        vals = self._valores(r.json(), "INGRESOS", "Salario principal")
        assert len(vals) == 1
        assert vals[0]["presupuestado"] == 150000

    def test_otro_asesor_403(self, client, cliente, otro_asesor_headers):
        r = client.post(f"/presupuesto/{cliente.id}/2026/onboarding", json=self.BODY, headers=otro_asesor_headers)
        assert r.status_code == 403
