# utils.py
from .tables import E

def permutar(bits, tabla):
    """
    Realiza la permutación de un bloque de bits según la tabla dada.
    """
    return [bits[i] for i in tabla]

def xor(bits1, bits2):
    """
    Realiza la operación XOR entre dos bloques de bits.
    """
    return [a ^ b for a, b in zip(bits1, bits2)]

def dividir(bits, n):
    """
    Divide un bloque de bits en dos mitades.
    """
    return bits[:n], bits[n:]

def expandir(bits):
    """
    Expande un bloque de 32 bits a 48 bits usando la tabla E.
    """
    return permutar(bits, E)

def texto_a_bits(texto):
    """
    Convierte un texto en su representación binaria.
    """
    return [int(bit) for char in texto for bit in f"{ord(char):08b}"]

def bits_a_texto(bits):
    """
    Convierte un bloque de bits a su representación en texto.
    """
    chars = [chr(int(''.join(map(str, bits[i:i+8])), 2)) for i in range(0, len(bits), 8)]
    return ''.join(chars)

def bytes_a_bits(bytes_data):
    """
    Convierte bytes directamente a bits sin pasar por texto.
    """
    bits = []
    for byte in bytes_data:
        bits.extend([int(bit) for bit in f"{byte:08b}"])
    return bits

def bits_a_bytes(bits):
    """
    Convierte bits directamente a bytes sin pasar por texto.
    """
    bytes_list = []
    for i in range(0, len(bits), 8):
        byte_bits = bits[i:i+8]
        if len(byte_bits) < 8:
            byte_bits = byte_bits + [0] * (8 - len(byte_bits))
        byte_value = int(''.join(map(str, byte_bits)), 2)
        bytes_list.append(byte_value)
    return bytes(bytes_list)