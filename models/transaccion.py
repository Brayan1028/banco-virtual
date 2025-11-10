from datetime import datetime

class Transaccion:
    def __init__(self, id, cuenta_id, tipo, monto, fecha=None):
        self.id = id
        self.cuenta_id = cuenta_id
        self.tipo = tipo              # "deposito", "retiro", "transferencia"
        self.monto = monto
        self.fecha = fecha or datetime.now()

    def __repr__(self):
        return f"<Transaccion {self.id}: {self.tipo} {self.monto} en cuenta {self.cuenta_id} ({self.fecha})>"

    def to_dict(self):
        return {
            "id": self.id,
            "cuenta_id": self.cuenta_id,
            "tipo": self.tipo,
            "monto": float(self.monto),
            "fecha": self.fecha.strftime("%Y-%m-%d %H:%M:%S")
        }