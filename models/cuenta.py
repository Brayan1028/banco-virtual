class Cuenta:
    def __init__(self, id, usuario_id, numero_cuenta, saldo=0.0):
        self.id = id
        self.usuario_id = usuario_id
        self.numero_cuenta = numero_cuenta
        self.saldo = saldo

    def depositar(self, monto):
        """Aumenta el saldo de la cuenta si el monto es positivo."""
        if monto > 0:
            self.saldo += monto
            return True
        return False

    def retirar(self, monto):
        """Disminuye el saldo si hay fondos suficientes."""
        if 0 < monto <= self.saldo:
            self.saldo -= monto
            return True
        return False

    def __repr__(self):
        return f"<Cuenta {self.numero_cuenta} - Usuario {self.usuario_id}: Saldo {self.saldo:.2f}>"

    def to_dict(self):
        return {
            "id": self.id,
            "usuario_id": self.usuario_id,
            "numero_cuenta": self.numero_cuenta,
            "saldo": float(self.saldo)
        }