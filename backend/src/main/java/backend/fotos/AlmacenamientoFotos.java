package backend.fotos;

import backend.documentos.AlmacenamientoDocumentos;

/**
 * Puerto dedicado al bucket de fotos personalizadas (perfil/vehículo).
 * No reutiliza el bean de evidencias SOAT/TIVE/licencia.
 */
public final class AlmacenamientoFotos {
    private final AlmacenamientoDocumentos delegate;
    private final boolean persistente;
    private final boolean rechazarFakeEnHosting;

    public AlmacenamientoFotos(AlmacenamientoDocumentos delegate) {
        this(delegate, true, false);
    }

    public AlmacenamientoFotos(
            AlmacenamientoDocumentos delegate,
            boolean persistente,
            boolean rechazarFakeEnHosting) {
        this.delegate = delegate;
        this.persistente = persistente;
        this.rechazarFakeEnHosting = rechazarFakeEnHosting;
    }

    public boolean esPersistente() {
        return persistente;
    }

    public void guardar(String objectKey, byte[] contenido, String contentType) {
        if (!persistente && rechazarFakeEnHosting) {
            throw FotoException.storage(
                    "Almacenamiento de fotos no configurado (modo fake). "
                            + "Configure MYCAR_FOTOS_MODO=supabase y credenciales en el servidor.");
        }
        delegate.guardar(objectKey, contenido, contentType);
    }

    public byte[] leer(String objectKey) {
        return delegate.leer(objectKey);
    }

    public boolean confirmarExistencia(String objectKey) {
        return delegate.confirmarExistencia(objectKey);
    }

    public void borrarLogicoHuerfano(String objectKey) {
        delegate.borrarLogicoHuerfano(objectKey);
    }
}
