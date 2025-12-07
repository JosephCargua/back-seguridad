# decrypt.py

from .tables import IP, IP_INV, P, S_BOXES
from .keyschedule import generar_claves
from .utils import permutar, xor, dividir, expandir

def ronda(izquierda, derecha, subclave):
    """
    Realiza una ronda de Feistel, expandiendo, realizando XOR con la subclave, y permutando.
    """
    # Expansión del lado derecho
    derecha_expandidos = expandir(derecha)
    
    # Realizar XOR con la subclave
    derecha_xored = xor(derecha_expandidos, subclave)
    
    # Aplicar las S-boxes
    salida_sbox = []
    for i in range(8):
        # Obtener 6 bits para cada S-box
        bits = derecha_xored[i*6:(i+1)*6]
        fila = int(str(bits[0]) + str(bits[5]), 2)  # Fila de la S-box
        columna = int("".join(map(str, bits[1:5])), 2)  # Columna de la S-box
        valor_sbox = S_BOXES[i][fila][columna]
        
        # Convertir el valor de la S-box a 4 bits
        salida_sbox.extend([int(bit) for bit in f"{valor_sbox:04b}"])
    
    # Realizar permutación P
    salida_permutada = permutar(salida_sbox, P)
    
    # Realizar XOR con la mitad izquierda
    nueva_izquierda = xor(izquierda, salida_permutada)
    
    return nueva_izquierda, derecha


def des_decrypt(bits_64, clave_bits):
    """
    Desencripta un bloque de 64 bits usando DES.
    """
    # Generar las subclaves
    subclaves = generar_claves(clave_bits)
    
    # Aplicar la permutación inicial (IP)
    bits_64_permutados = permutar(bits_64, IP)
    
    # Dividir en dos mitades
    izquierda, derecha = dividir(bits_64_permutados, 32)
    
    # Realizar 16 rondas de Feistel, usando las subclaves en orden inverso
    for i in range(15, -1, -1):  # Rondas en orden inverso
        izquierda, derecha = ronda(izquierda, derecha, subclaves[i])
    
    # Intercambiar las mitades y aplicar la permutación final (IP_INV)
    bits_descifrados = permutar(derecha + izquierda, IP_INV)
    
    return bits_descifrados
