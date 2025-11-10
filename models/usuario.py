from werkzeug.security import generate_password_hash, check_password_hash

class Usuario:
    def __init__(self, id, name, email, password=None, password_hash=None):
        self.id = id
        self.name = name
        self.email = email
        # Si recibimos un hash desde la BD lo usamos, si no generamos uno nuevo
        if password_hash:
            self.password_hash = password_hash
        elif password:
            self.password_hash = generate_password_hash(password)
        else:
            self.password_hash = None

    def verificar_password(self, password):
        """Verifica si la contraseña ingresada coincide con el hash almacenado."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<Usuario {self.id}: {self.name}, {self.email}>"

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email
            # Nota: no devolvemos el hash en un dict público por seguridad
        }