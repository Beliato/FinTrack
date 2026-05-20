"""
Script de seed para crear usuarios de prueba e importar el Excel de Carolina Vargas.

Uso:
  cd backend
  python scripts/seed_carolina.py

Las credenciales se leen desde variables de entorno o desde el archivo .env:
  ASESOR_EMAIL      (default: asesor@fintrack.com)
  ASESOR_PASSWORD   (requerido)
  CAROLINA_EMAIL    (default: carolina@fintrack.com)
  CAROLINA_PASSWORD (requerido)
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import Usuario, Cliente, Configuracion
from app.models.usuario import Moneda, Rol
from app.services.excel_import import importar_excel

EXCEL_PATH = Path(__file__).parent.parent.parent / "A. Carolina (1).xlsx"

ASESOR_EMAIL = os.getenv("ASESOR_EMAIL", "asesor@fintrack.com")
ASESOR_PASSWORD = os.getenv("ASESOR_PASSWORD", "")
CAROLINA_EMAIL = os.getenv("CAROLINA_EMAIL", "carolina@fintrack.com")
CAROLINA_PASSWORD = os.getenv("CAROLINA_PASSWORD", "")


def seed():
    if not ASESOR_PASSWORD or not CAROLINA_PASSWORD:
        print("❌ Error: define ASESOR_PASSWORD y CAROLINA_PASSWORD como variables de entorno.")
        print("   Ejemplo: ASESOR_PASSWORD=MiClave123! CAROLINA_PASSWORD=OtraClave! python scripts/seed_carolina.py")
        sys.exit(1)

    db = SessionLocal()
    try:
        # 1. Crear asesor
        asesor = db.query(Usuario).filter(Usuario.email == ASESOR_EMAIL).first()
        if not asesor:
            asesor = Usuario(
                email=ASESOR_EMAIL,
                hashed_password=hash_password(ASESOR_PASSWORD),
                nombre="Asesor FinTrack",
                rol=Rol.ASESOR,
                moneda_preferida=Moneda.CRC,
            )
            db.add(asesor)
            db.commit()
            db.refresh(asesor)
            print(f"✓ Asesor creado: {ASESOR_EMAIL}")
        else:
            print(f"→ Asesor ya existe: {ASESOR_EMAIL}")

        # 2. Crear usuario cliente de prueba
        usuario_carolina = db.query(Usuario).filter(Usuario.email == CAROLINA_EMAIL).first()
        if not usuario_carolina:
            usuario_carolina = Usuario(
                email=CAROLINA_EMAIL,
                hashed_password=hash_password(CAROLINA_PASSWORD),
                nombre="Carolina Vargas",
                rol=Rol.CLIENTE,
                moneda_preferida=Moneda.CRC,
            )
            db.add(usuario_carolina)
            db.commit()
            db.refresh(usuario_carolina)
            print(f"✓ Usuario cliente creado: {CAROLINA_EMAIL}")
        else:
            print(f"→ Usuario cliente ya existe: {CAROLINA_EMAIL}")

        # 3. Crear perfil de cliente
        cliente_carolina = db.query(Cliente).filter(Cliente.usuario_id == usuario_carolina.id).first()
        if not cliente_carolina:
            cliente_carolina = Cliente(
                usuario_id=usuario_carolina.id,
                asesor_id=asesor.id,
                pais="Costa Rica",
                celular=None,   # No almacenar datos personales reales en el seed
                instagram=None,
            )
            db.add(cliente_carolina)
            db.commit()
            db.refresh(cliente_carolina)
            print(f"✓ Cliente creado (ID: {cliente_carolina.id})")
        else:
            print(f"→ Cliente ya existe (ID: {cliente_carolina.id})")

        # 4. Configuración: tipo de cambio USD/CRC
        tc = db.query(Configuracion).filter(Configuracion.clave == "tipo_cambio_usd_crc").first()
        if not tc:
            db.add(Configuracion(clave="tipo_cambio_usd_crc", valor="520"))
            db.commit()
            print("✓ Tipo de cambio configurado: 1 USD = ₡520")

        # 5. Importar Excel (opcional)
        if not EXCEL_PATH.exists():
            print(f"\n⚠ No se encontró el Excel en: {EXCEL_PATH}")
            print("  Copia el archivo 'A. Carolina (1).xlsx' a la raíz del proyecto FinTrack/ para importar datos.")
            print("\n✅ Seed básico completado (sin datos de presupuesto).")
            return

        print(f"\n📂 Importando Excel: {EXCEL_PATH.name}")
        resumen = importar_excel(db, cliente_carolina.id, str(EXCEL_PATH))
        print("\n✅ Importación completada:")
        for k, v in resumen.items():
            print(f"   {k}: {v}")

    except Exception as e:
        db.rollback()
        print(f"\n❌ Error: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
