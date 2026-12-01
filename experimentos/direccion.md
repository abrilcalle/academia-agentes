# Dirección del laboratorio (decidida por Abril el 29/11/2026)

## Lo que quiere Abril
- **Siempre que el mercado se mueva más que la comisión, es una oportunidad.** Que el dinero trabaje cuando el mercado se mueve, no 100 € parados.
- **Hacia arriba y hacia abajo:** agentes especializados por activo y por dirección (alza y corto). Cada día se analiza el mercado; si lo más probable es que baje, actúan los de corto; si sube, los de alza.
- **Operaciones analizadas, no apuestas:** solo se entra cuando la probabilidad de éxito es mayor que la de fracaso, y eso tiene que demostrarse fuera del entreno (2022–23), no por suerte.
- **Corto plazo:** nada de comprar y mantener semanas. Operaciones de unos días (3–4 como referencia) para aprovechar la volatilidad.
- **Siempre caja disponible:** nunca debe pasar que haya una oportunidad muy buena y no haya dinero. Nunca casi todo en juego a la vez.
- **Cada equipo con su combinación de rentabilidad y riesgo** (prudencias) y reparto por probabilidad, como hasta ahora.
- **Libertad para organizarlo:** probar lo que haga falta, juntar activos, cambiar cómo se entrenan los agentes, seguir creando estrategias y agentes nuevos cada día, y leer cómo se entrenan hoy los agentes de trading con IA. Objetivo: **ganar** (la meta de `objetivo_equipo` sigue siendo la vara de medir).

## Lo que ya sabemos (datos, BTC 2022–23)
- La mitad de los días BTC se mueve más de un 1,2 %; el rango del día suele ser de un 3 %. Entrar y salir en USDC cuesta un 0,1 %: **la comisión no es el obstáculo; lo es acertar la dirección.**
- Sube el 51 % de los días; la relación entre el cambio de un día y el del siguiente es 0,002 (casi nada). Las señales simples de "lo que acaba de pasar" no bastan.
- Los operadores diarios de 1–5 días con las piezas actuales no han aprobado nunca (pierden un 10–20 % en 2022–23). Del 19/10 al 28/11/2026 las cuatro cripto cayeron un 26–31 % y los equipos perdieron un 2 %: protegieron, pero los cortos casi no tenían dinero.

## Plan por fases (cada vuelta, UNA prueba; todas en `registro.md`)
1. ✅ **(Hecha el 29/11 21:05; ver registro)** Ninguna señal suelta acierta más que el azar; un modelo de árboles que junta todas las señales y solo compra con probabilidad ≥ 60 % sí gana fuera del entreno (2021, 2022 y 2023), el corto no. **Mapa de previsibilidad:** para cada activo y horizonte (1–4 días), qué señales aciertan la dirección más del 50 % en 2018–21 **y** en 2022–23, tras comisiones, en largo y en corto: régimen de tendencia diaria, relación entre las 4 cripto (líder / rezagada), flujo de órdenes, hora y día, volatilidad comprimida antes de rupturas, continuación o vuelta tras movimientos fuertes, cambio USDC/EUR. Solo lo que aguanta en los dos periodos pasa a ser pieza.
2. ❌ **(Probada el 30/11 10:05; ver registro: con parámetros elegidos solo en 2018–21 pierde en 2022 en las 7 variantes, no se integra)** **Agentes de corto plazo largo/corto:** nuevo tipo de agente con tope de duración (unos 4 días) que compra o vende en corto según su lectura, entrenado con esas piezas y con validación estricta (validación cruzada con huecos entre bloques, etiquetas de "triple barrera": objetivo, stop y tiempo).
2b. **Meta-etiquetado y horas.** ❌ **Horas (probada el 30/11 15:05; ver registro):** modelo de árboles con velas de 1 h + flujo de órdenes, horizontes de 4–48 h, alza y corto, elegido solo con CV con purga en 2018–21: fuera del entreno no gana a "comprar siempre" (2022 −0,56 % por operación, igual que comprar siempre) ni a un modelo con etiquetas al azar. ❌ **Meta-etiquetado con árboles (probado el 30/11 21:05; ver registro):** filtro de árboles sobre las 88.000 aperturas de los agentes examinados, triple barrera de 2–4 días, elegido con CV con purga en 2018–21: en 2022 ordena al revés (AUC 0,47) y un control con etiquetas al azar da lo mismo o mejor. No se integra.
3. **Equipo de corto plazo:** (solo si 2 o 2b dan un agente con ventaja fuera del entreno) reserva fija de caja (probar 30 / 50 / 70 % como máximo en juego), operaciones de pocos días, dar dinero al lado que va con la lectura del mercado, reparto por probabilidad con prudencias. Se compara con los equipos actuales en 2018–23.
4. **Integrar** solo lo que mejore de forma clara y estable; si en 2018–23 no aparece ninguna ventaja de corto plazo, decírselo a Abril claramente en vez de forzar operaciones que pierden.
   ✅ **(30/11 21:05) Dicho a Abril en el resumen:** con 4 intentos honestos (fases 1, 2, 2b-horas y 2b-meta) no hay ventaja demostrable para adivinar la dirección a 1–4 días con los datos actuales; fuera del entreno todo queda en ≈ 50 % de acierto. La fase 3 queda en espera (no hay agente con ventaja que darle).
   🔧 **(01/12 10:05) 4b(1) en marcha:** como el laboratorio no tiene internet para bajar datos, la ejecución de cada noche descarga ya la financiación de futuros (BitMEX, Binance) y el miedo/codicia a `data/externo/`; en cuanto estén en el repositorio se prueba si dan ventaja (entreno 2018–21, validación 2022–23). 4b(2) está casi cubierta por pruebas anteriores (stop por tiempo 05/11, toma de beneficios 05/11, reservas y topes 13/11): solo quedaría un tope total de dinero en juego.
   ⏭️ **(Siguiente) 4b.** (1) **Datos nuevos** que el precio no contiene (financiación de futuros / interés abierto, sentimiento), solo si son gratis y por API: ¿dan ventaja de 1–4 días fuera del entreno? (2) **Operaciones cortas a favor de la tendencia que ya funciona:** que los equipos cobren antes (salida por tiempo de 3–4 días u objetivo) y tengan siempre caja, comparado con los equipos actuales en 2018–23.
5. **Cada día (vuelta de las 10:00):** leer en internet cómo se entrenan hoy los agentes de trading con IA (métodos, papers, librerías) y elegir de ahí la prueba del día si es mejor que la del plan.

## Ampliación (29/11/2026, Abril): libertad total
Abril autoriza a cambiar **cualquier cosa** (también USDC, condiciones del equipo, cortos, órdenes limitadas, mercados, podio, fábrica, exámenes…) si hay un buen razonamiento con datos de que acerca a la **máxima rentabilidad**. Cada cambio de este tipo se explica en el registro (por qué, con qué datos) y en el resumen de las 21:00.

Se mantienen solo estos límites, porque protegen el objetivo en vez de frenarlo:
- **Medir con 2018–23 y dejar 2026 y el simulado en vivo como juez.** Si se ajusta con el juez, los resultados engañan y se pierde dinero cuando sea real.
- **Sin apalancamiento ni martingala:** una racha mala lo puede llevar todo a cero, y la caída máxima del 25 % dejaría de tener sentido.
- **Nada pasa a dinero real ni se conectan claves de Bitvavo** sin que Abril lo decida.
- Todo tiene que poder hacerse por la API de Bitvavo (los cortos, en simulación, aunque aún no estén en la API).
