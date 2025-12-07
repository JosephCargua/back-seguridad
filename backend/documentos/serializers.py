from rest_framework import serializers
from .models import Documento, PermisoDocumento
from django.contrib.auth.models import User
from seguridad.aes.aes128 import decrypt_aes
import base64


class PermisoDocumentoSerializer(serializers.ModelSerializer):
    usuario_username = serializers.CharField(source='usuario.username', read_only=True)
    usuario_email = serializers.CharField(source='usuario.email', read_only=True)

    class Meta:
        model = PermisoDocumento
        fields = ['id', 'usuario', 'usuario_username', 'usuario_email', 'permiso', 'fecha_asignacion']
        read_only_fields = ['fecha_asignacion']


class DocumentoSerializer(serializers.ModelSerializer):
    autor_username = serializers.CharField(source='autor.username', read_only=True)
    destinatarios_info = serializers.SerializerMethodField()
    permisos = PermisoDocumentoSerializer(source='permisodocumento_set', many=True, read_only=True)

    class Meta:
        model = Documento
        fields = [
            'id', 'titulo', 'contenido', 'tipo', 'categoria', 'estado', 'es_borrador',
            'archivo_pdf', 'firmado_qr', 'clave_cifrado', 'autor', 'autor_username',
            'destinatarios', 'destinatarios_info', 'permisos', 'fecha_creacion',
            'fecha_modificacion', 'fecha_envio'
        ]
        read_only_fields = ['autor', 'fecha_creacion', 'fecha_modificacion']

    def get_destinatarios_info(self, obj):
        return [{'id': u.id, 'username': u.username, 'email': u.email} for u in obj.destinatarios.all()]
    
    def to_representation(self, instance):
        """
        Descifra el contenido con AES si el documento es CIFRADO
        """
        data = super().to_representation(instance)
        
        if instance.categoria == "CIFRADO":
            clave_aes = "grupo4jdsa"  # Clave AES por defecto
            try:
                # Intentar descifrar el título
                # Leer directamente desde la instancia para evitar problemas de codificación
                if instance.titulo:
                    try:
                        titulo_raw = instance.titulo  # Leer directamente del modelo
                        descifrado_exitoso = False
                        print(f"Intento descifrar título CIFRADO, longitud: {len(titulo_raw)}, primeros 50 chars: {repr(titulo_raw[:50])}")
                        
                        # Primero intentar como base64 (prioridad)
                        if len(titulo_raw) > 0:
                            # Verificar si parece base64 (solo caracteres base64 válidos)
                            import re
                            es_posible_base64 = bool(re.match(r'^[A-Za-z0-9+/]*={0,2}$', titulo_raw)) and len(titulo_raw) % 4 == 0
                            print(f"¿Es posible base64? {es_posible_base64}")
                            
                            if es_posible_base64 and len(titulo_raw) >= 4:
                                try:
                                    titulo_bytes = base64.b64decode(titulo_raw, validate=True)
                                    print(f"Base64 decodificado, longitud bytes: {len(titulo_bytes)}")
                                    if len(titulo_bytes) % 16 == 0:
                                        titulo_decrypted = decrypt_aes(titulo_bytes, clave_aes)
                                        data['titulo'] = titulo_decrypted.decode('utf-8', errors='ignore')
                                        print(f"Título descifrado correctamente (base64)")
                                        descifrado_exitoso = True
                                    else:
                                        print(f"Longitud de bytes base64 no es múltiplo de 16: {len(titulo_bytes)}")
                                except Exception as e:
                                    print(f"No se pudo descifrar como base64: {e}")
                                    import traceback
                                    traceback.print_exc()
                            
                            # Si no funcionó base64, intentar como bytes binarios
                            # Usar encode('latin1') que puede codificar cualquier byte (0-255)
                            if not descifrado_exitoso:
                                try:
                                    # Intentar codificar usando latin1 que mapea 1:1 bytes a caracteres
                                    # Esto es seguro porque latin1 puede representar cualquier byte
                                    # Filtrar solo caracteres en el rango válido para latin1 (0-255)
                                    # Si hay caracteres fuera de este rango, puede que ya esté descifrado
                                    titulo_filtrado = ''.join(c for c in titulo_raw if ord(c) < 256)
                                    
                                    if len(titulo_filtrado) != len(titulo_raw):
                                        print(f"Advertencia: Título contiene caracteres fuera del rango 0-255 (filtrados {len(titulo_raw) - len(titulo_filtrado)} caracteres)")
                                        print(f"Esto sugiere que el título puede estar ya descifrado o corrupto")
                                    
                                    if len(titulo_filtrado) > 0:
                                        titulo_bytes = titulo_filtrado.encode('latin1')
                                        print(f"Codificado con latin1, longitud bytes: {len(titulo_bytes)}, primeros bytes: {list(titulo_bytes[:20])}")
                                        
                                        # Si la longitud no es múltiplo de 16, puede estar corrupto o incompleto
                                        # Intentar ajustar al múltiplo de 16 más cercano (rellenar o truncar)
                                        original_len = len(titulo_bytes)
                                        if len(titulo_bytes) % 16 != 0:
                                            # Ajustar al múltiplo de 16 más cercano rellenando con ceros
                                            padding_needed = 16 - (len(titulo_bytes) % 16)
                                            titulo_bytes = titulo_bytes + bytes([0] * padding_needed)
                                            print(f"Ajustado longitud de {original_len} a {len(titulo_bytes)} bytes (agregado padding de {padding_needed} bytes)")
                                        
                                        if len(titulo_bytes) >= 16:
                                            try:
                                                titulo_decrypted = decrypt_aes(titulo_bytes, clave_aes)
                                                # Remover padding nulo al final
                                                titulo_decrypted = titulo_decrypted.rstrip(b'\x00')
                                                data['titulo'] = titulo_decrypted.decode('utf-8', errors='ignore')
                                                print(f"Título descifrado correctamente (bytes binarios con ajuste)")
                                                descifrado_exitoso = True
                                            except Exception as e_decrypt:
                                                print(f"Error al descifrar bytes (incluso con ajuste): {e_decrypt}")
                                                import traceback
                                                traceback.print_exc()
                                                # Probablemente no está cifrado o la clave es incorrecta
                                                print(f"Título no se pudo descifrar con AES")
                                        else:
                                            print(f"Longitud de bytes es muy corta: {len(titulo_bytes)}")
                                            # Verificar si parece texto legible
                                            try:
                                                # Si puede codificarse en UTF-8 y tiene solo caracteres imprimibles, ya está descifrado
                                                test_utf8 = titulo_raw.encode('utf-8', errors='ignore')
                                                printable_count = sum(1 for b in test_utf8[:min(100, len(test_utf8))] if 32 <= b <= 126 or b in [9, 10, 13])
                                                if len(test_utf8) > 0 and printable_count > len(test_utf8[:min(100, len(test_utf8))]) * 0.8:
                                                    print(f"Título parece ya estar descifrado (mayoría de caracteres imprimibles)")
                                            except:
                                                pass
                                    else:
                                        print(f"Título filtrado está vacío, no se puede descifrar")
                                except Exception as e:
                                    print(f"Error al procesar título como bytes binarios: {e}")
                                    import traceback
                                    traceback.print_exc()
                        
                        if not descifrado_exitoso:
                            print(f"Título no se pudo descifrar, usando tal como viene (puede que ya esté descifrado)")
                    except Exception as e:
                        print(f"Error al descifrar título: {e}")
                        import traceback
                        traceback.print_exc()
                
                # Intentar descifrar el contenido
                # Leer directamente desde la instancia para evitar problemas de codificación
                if instance.contenido:
                    try:
                        contenido_raw = instance.contenido  # Leer directamente del modelo
                        descifrado_exitoso = False
                        print(f"Intento descifrar contenido CIFRADO, longitud: {len(contenido_raw)}, primeros 100 chars: {repr(contenido_raw[:100])}")
                        
                        # Primero intentar como base64 (prioridad)
                        if len(contenido_raw) > 0:
                            # Verificar si parece base64 (solo caracteres base64 válidos)
                            import re
                            es_posible_base64 = bool(re.match(r'^[A-Za-z0-9+/]*={0,2}$', contenido_raw)) and len(contenido_raw) % 4 == 0
                            print(f"¿Es posible base64? {es_posible_base64}")
                            
                            if es_posible_base64 and len(contenido_raw) >= 4:
                                try:
                                    contenido_bytes = base64.b64decode(contenido_raw, validate=True)
                                    print(f"Base64 decodificado, longitud bytes: {len(contenido_bytes)}")
                                    if len(contenido_bytes) % 16 == 0:
                                        contenido_decrypted = decrypt_aes(contenido_bytes, clave_aes)
                                        data['contenido'] = contenido_decrypted.decode('utf-8', errors='ignore')
                                        print(f"Contenido descifrado correctamente (base64)")
                                        descifrado_exitoso = True
                                    else:
                                        print(f"Longitud de bytes base64 no es múltiplo de 16: {len(contenido_bytes)}")
                                except Exception as e:
                                    print(f"No se pudo descifrar como base64: {e}")
                                    import traceback
                                    traceback.print_exc()
                            
                            # Si no funcionó base64, intentar como bytes binarios
                            # Usar encode('latin1') que puede codificar cualquier byte (0-255)
                            if not descifrado_exitoso:
                                try:
                                    # Intentar codificar usando latin1 que mapea 1:1 bytes a caracteres
                                    # Esto es seguro porque latin1 puede representar cualquier byte
                                    # Filtrar solo caracteres en el rango válido para latin1 (0-255)
                                    # Si hay caracteres fuera de este rango, puede que ya esté descifrado
                                    contenido_filtrado = ''.join(c for c in contenido_raw if ord(c) < 256)
                                    
                                    if len(contenido_filtrado) != len(contenido_raw):
                                        print(f"Advertencia: Contenido contiene caracteres fuera del rango 0-255 (filtrados {len(contenido_raw) - len(contenido_filtrado)} caracteres)")
                                        print(f"Esto sugiere que el contenido puede estar ya descifrado o corrupto")
                                    
                                    if len(contenido_filtrado) > 0:
                                        contenido_bytes = contenido_filtrado.encode('latin1')
                                        print(f"Codificado con latin1, longitud bytes: {len(contenido_bytes)}, primeros bytes: {list(contenido_bytes[:20])}")
                                        
                                        # Si la longitud no es múltiplo de 16, puede estar corrupto o incompleto
                                        # Intentar ajustar al múltiplo de 16 más cercano (rellenar o truncar)
                                        original_len = len(contenido_bytes)
                                        if len(contenido_bytes) % 16 != 0:
                                            # Ajustar al múltiplo de 16 más cercano rellenando con ceros
                                            padding_needed = 16 - (len(contenido_bytes) % 16)
                                            contenido_bytes = contenido_bytes + bytes([0] * padding_needed)
                                            print(f"Ajustado longitud de {original_len} a {len(contenido_bytes)} bytes (agregado padding de {padding_needed} bytes)")
                                        
                                        if len(contenido_bytes) >= 16:
                                            try:
                                                contenido_decrypted = decrypt_aes(contenido_bytes, clave_aes)
                                                # Remover padding nulo al final
                                                contenido_decrypted = contenido_decrypted.rstrip(b'\x00')
                                                data['contenido'] = contenido_decrypted.decode('utf-8', errors='ignore')
                                                print(f"Contenido descifrado correctamente (bytes binarios con ajuste)")
                                                descifrado_exitoso = True
                                            except Exception as e_decrypt:
                                                print(f"Error al descifrar bytes (incluso con ajuste): {e_decrypt}")
                                                import traceback
                                                traceback.print_exc()
                                                # Probablemente no está cifrado o la clave es incorrecta
                                                print(f"Contenido no se pudo descifrar con AES")
                                        else:
                                            print(f"Longitud de bytes es muy corta: {len(contenido_bytes)}")
                                            # Verificar si parece texto legible
                                            try:
                                                # Si puede codificarse en UTF-8 y tiene solo caracteres imprimibles, ya está descifrado
                                                test_utf8 = contenido_raw.encode('utf-8', errors='ignore')
                                                printable_count = sum(1 for b in test_utf8[:min(100, len(test_utf8))] if 32 <= b <= 126 or b in [9, 10, 13])
                                                if len(test_utf8) > 0 and printable_count > len(test_utf8[:min(100, len(test_utf8))]) * 0.8:
                                                    print(f"Contenido parece ya estar descifrado (mayoría de caracteres imprimibles)")
                                            except:
                                                pass
                                    else:
                                        print(f"Contenido filtrado está vacío, no se puede descifrar")
                                except Exception as e:
                                    print(f"Error al procesar contenido como bytes binarios: {e}")
                                    import traceback
                                    traceback.print_exc()
                        
                        if not descifrado_exitoso:
                            print(f"Contenido no se pudo descifrar, usando tal como viene (puede que ya esté descifrado)")
                    except Exception as e:
                        print(f"Error al descifrar contenido: {e}")
                        import traceback
                        traceback.print_exc()
            except Exception as e:
                print(f"Error general al descifrar documento CIFRADO: {e}")
                import traceback
                traceback.print_exc()
        
        return data


class DocumentoListSerializer(serializers.ModelSerializer):
    autor_username = serializers.CharField(source='autor.username', read_only=True)
    titulo_masked = serializers.SerializerMethodField()
    contenido_masked = serializers.SerializerMethodField()

    class Meta:
        model = Documento
        fields = [
            'id', 'titulo', 'titulo_masked', 'contenido_masked', 'tipo', 'categoria',
            'estado', 'es_borrador', 'autor_username', 'fecha_creacion', 'fecha_envio'
        ]

    def get_titulo_masked(self, obj):
        return obj.get_masked_titulo()

    def get_contenido_masked(self, obj):
        return obj.get_masked_contenido()
