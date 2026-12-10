---
name: radar-precios
description: Saca la foto diaria de precios de celulares de deVentas contra Cetrogar, Oncity y Frávega, la guarda en el repo y cuenta qué cambió. Usar cuando digan "corré el radar", "radar de precios", "foto de precios" o desde la tarea programada.
---

# Radar de precios

## Pasos
1. Corré `python3 radar.py` desde la raíz del repo. Tarda menos de un minuto.
2. Leé `ultimo-resumen.md`. Los números salen de ahí: no los recalcules ni los redondees distinto.
3. Escribí un resumen corto en español (máximo 5 líneas) para alguien del área comercial:
   - en cuántos modelos deVentas tiene el precio más bajo;
   - los modelos donde pierde y contra quién, con la diferencia;
   - qué cambió contra la foto anterior (si no hay foto anterior, decilo);
   - si hubo errores de algún sitio, nombralos (desde la nube, Frávega suele dar 403: es un bloqueo conocido de su lado).
   Sin opiniones ni recomendaciones: solo lo que dicen los números.
4. Guardá los cambios con un commit con el mensaje `Foto de precios AAAA-MM-DD` (la fecha de la foto) y subilos
   **directo a la rama principal**, porque `fotos/` es la historia del radar:
   `git add fotos ultimo-resumen.md && git commit -m "Foto de precios AAAA-MM-DD" && git push origin HEAD:main`
   (en la nube el repo arranca sin rama: no hagas checkout, empujá `HEAD` a `main`).
5. Respondé con el resumen del paso 3.

## Si algo falla
- Si un sitio devuelve error (por ejemplo, 403 o tiempo de espera), igual guardá la foto con los demás
  y avisá cuál falló. Si fallan los tres, no hagas commit y explicá el error.
- Si el error dice que no se puede conectar al sitio, probablemente el entorno no tiene habilitado ese dominio.
