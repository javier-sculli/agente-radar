# CLAUDE.md — Agente radar de precios

> Lo primero que lee Claude al abrir este repo, en tu compu o en la nube.

## Qué es
- **En una línea:** un agente que todos los días saca una foto de los precios de los celulares de deventas.com
  contra Cetrogar, Oncity y Frávega, la guarda en este repo y cuenta qué cambió.
- **Dueño:** <tu nombre>
- **Estado:** en prueba (ejercicio del Programa IA)

## Cómo se corre
```bash
python3 radar.py
```
- No necesita instalar nada ni claves: Python con su librería estándar y sitios públicos.
- Corre solo: una tarea programada en claude.ai/code ejecuta la skill `radar-precios` todos los días.
- Necesita salida a internet hacia `deventas.com`, `www.cetrogar.com.ar`, `www.oncity.com` y `www.fravega.com`
  (en la nube, se habilitan en el entorno).

## Estructura
| Archivo | Qué tiene |
|---|---|
| `radar.py` | Lee los cuatro sitios, cruza por modelo y capacidad, guarda la foto y escribe el resumen |
| `fotos/` | Una foto por día (`AAAA-MM-DD.json`). Es la historia: no se borra |
| `ultimo-resumen.md` | La tabla de la última foto contra la anterior |
| `.claude/skills/radar-precios/` | La skill que corre el agente |

## Reglas de trabajo
1. **Lo que es regla va en código; lo que es criterio va con IA.** Los precios, mínimos y diferencias salen de
   `radar.py`. Claude no inventa ni corrige números: si algo no cierra, lo dice.
2. **No hay claves.** Si algún día hacen falta, van en las variables del entorno, nunca en el código.
3. **Las fotos no se tocan a mano** ni se borran. Una foto mala se explica en el mensaje del commit.
4. **Si un sitio falla**, la foto sigue con los demás y el error queda en el resumen.
5. **Cambios al código**, solo cuando se pidan, y en una rama aparte para revisarlos.

## Convenciones
- Precios en pesos, tal como los publica cada sitio.
- No cuentan combos ni lo que vende deVentas como vendedor dentro de Frávega. En Cetrogar y Oncity, solo con stock.
- Fechas en formato `AAAA-MM-DD`.

## Decisiones
- La historia vive en el repo (`fotos/`) porque la máquina de la nube se borra después de cada corrida.

## Aprendizajes
- Frávega bloquea las máquinas de la nube (HTTP 403 de su CloudFront): desde la nube el radar compara contra Cetrogar y Oncity; desde una compu, también contra Frávega.

## Próximo paso
<qué querés sumarle: otro competidor, otra categoría, mandar el resumen a Slack…>
