# keyschedule.py

from .tables import PC1, PC2
from .utils import permutar, dividir

def generar_claves(clave_bits):
    """
    Genera las 16 subclaves a partir de la clave inicial de 56 bits.
    """
    # Aplicar PC1
    clave_permutada = permutar(clave_bits, PC1)

    # Dividir la clave en dos mitades
    izquierda, derecha = dividir(clave_permutada, 28)

    subclaves = []
    for i in range(16):
        # Desplazamiento
        izquierda = izquierda[1:] + [izquierda[:1]]
        derecha = derecha[1:] + [derecha[:1]]

        # Concatenar y aplicar PC2
        clave_combinada = izquierda + derecha
        subclave = permutar(clave_combinada, PC2)
        subclaves.append(subclave)

    return subclaves
