package backend.talleres.api;

import backend.catalogos.dao.TallerGlobalAdminDao;
import backend.talleres.model.DatosTaller.RegistrarTallerGlobalRequest;
import backend.talleres.model.DatosTaller.TallerGlobal;
import backend.talleres.service.TallerService;
import java.util.LinkedHashMap;
import java.util.Map;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.http.CacheControl;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * Catálogo oficial (taller_global). Autenticación por secreto admin,
 * no por sesión de usuario final.
 */
@RestController
@RequestMapping("/api/v1/rf34/admin")
@ConditionalOnProperty(prefix = "mycar.rf34", name = "api-habilitada", havingValue = "true")
public class TalleresAdminController {
    private final TallerService servicio;
    private final TallerGlobalAdminDao adminDao;

    public TalleresAdminController(TallerService servicio, TallerGlobalAdminDao adminDao) {
        this.servicio = servicio;
        this.adminDao = adminDao;
    }

    @GetMapping("/talleres-globales")
    public ResponseEntity<Map<String, Object>> listar(
            @RequestParam(required = false) String q,
            @RequestParam(defaultValue = "TODOS") String estado) {
        var items = adminDao.listar(q, estado).stream().map(adminDao::toMap).toList();
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("items", items);
        body.put("total", items.size());
        return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(body);
    }

    @PostMapping("/talleres-globales")
    public ResponseEntity<TallerGlobal> registrarGlobal(@RequestBody RegistrarTallerGlobalRequest body) {
        return ResponseEntity.ok().cacheControl(CacheControl.noStore())
                .body(servicio.registrarGlobalAdmin(body));
    }

    @PostMapping("/talleres-globales/{id}/desactivar")
    public ResponseEntity<Map<String, Object>> desactivar(@PathVariable long id) {
        var fila = adminDao.setEstado(id, "INACTIVO", null);
        return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(adminDao.toMap(fila));
    }

    @PostMapping("/talleres-globales/{id}/reactivar")
    public ResponseEntity<Map<String, Object>> reactivar(@PathVariable long id) {
        var fila = adminDao.setEstado(id, "ACTIVO", null);
        return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(adminDao.toMap(fila));
    }

    @org.springframework.web.bind.annotation.DeleteMapping("/talleres-globales/{id}")
    public ResponseEntity<Map<String, Object>> eliminar(@PathVariable long id) {
        var actual = adminDao.porId(id).orElseThrow();
        String nombre = actual.nombre();
        adminDao.eliminar(id);
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("id", id);
        body.put("eliminado", true);
        body.put("nombre", nombre == null ? "" : nombre);
        return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(body);
    }
}
