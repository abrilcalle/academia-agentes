# Academia de Agentes

Agentes de trading que aprenden solos sobre BTC-EUR (Bitvavo) y se ejecutan gratis cada día en GitHub.

## Cómo aprende cada agente
1. **Nace** con un nombre, una temporalidad (velas de 1 día, 4 horas o 1 hora) y una personalidad: prudente, equilibrada o atrevida (cuánto le preocupan las caídas).
2. **Estudia (2018–2021):** prueba las estrategias conocidas (medias, rupturas de las Tortugas, RSI, Bollinger, MACD, momentum, control de volatilidad, stops ATR, RSI-2 de Connors y Kronos cuando haya previsiones) con sus parámetros, filtros y stops.
3. **Inventa (2018–2021):** parte de las 3 estrategias que mejor le fueron (y, si hay previsiones, de "ceñirse a Kronos") y crea reglas propias que va perfeccionando generación a generación (algoritmo evolutivo: se quedan las mejores, se cruzan y se cambian un poco). Sus reglas pueden combinar:
   - condiciones de entrada y salida (medias, máximos y mínimos, RSI, impulso, volatilidad, Bollinger, MACD, previsiones de Kronos);
   - **stop que sube con el precio** (a un 3, 5 o 10 % del máximo alcanzado, o a varias veces el ATR): si entra a 10 y sube a 14, el stop va subiendo y asegura casi todo el recorrido;
   - objetivo de beneficio fijo o **el precio que prevé Kronos**;
   - **cuánto arriesgar** en cada operación (20 %, 50 % o todo el fondo) o ajustarlo a la volatilidad;
   - tiempo máximo en una operación.
   - **figuras de chartismo**: doble suelo (W), doble techo (M), triple suelo, hombro-cabeza-hombro (normal e invertido), triángulo ascendente, bandera alcista / patrón N, rebote en soporte (zona de demanda), pérdida de soporte y ruptura con volumen alto;
   - **flujo de órdenes (order flow)**: delta (compras agresivas menos ventas agresivas, de Binance BTC/EUR desde 2020), absorción compradora y divergencia de delta. Solo el delta por vela: el libro de órdenes (layering) no tiene histórico gratuito;
   - **datos externos (solo para el laboratorio)**: cada noche se guardan en `data/externo/` la financiación de los futuros perpetuos (Deribit BTC/ETH desde 2018–19, Binance desde 2020; BitMEX bloquea a GitHub) y el índice de miedo y codicia (alternative.me, desde 02/2018), el VIX (CBOE, desde 2015), el oro (PAXG de Binance, desde 2020) Nasdaq Composite (Nasdaq.com), dólar (EUR/USD del BCE), bono a 2 y 10 años (Tesoro de EE. UU.) y VXN (CBOE), todos sin clave desde 2015 (11/12/2026; FRED no responde desde GitHub sin clave y Yahoo/Stooq lo bloquean), y las noticias de GDELT (tono medio y número de artículos por día de bitcoin, cripto, ethereum, xrp y solana, desde 2017; 09/12/2026), y datos de la cadena (Coin Metrics Community, gratis: entradas/salidas y saldo de exchanges de BTC y ETH, MVRV, direcciones activas y transacciones de BTC/ETH/XRP, potencia de minado de BTC) y el dinero total en stablecoins (DefiLlama), desde 2017 (10/12/2026), y las visitas diarias a Wikipedia en inglés de Bitcoin, Ethereum, XRP, Solana y Cryptocurrency (atención del público, desde 2015; 11/12/2026) y la volatilidad implícita de las opciones de Deribit (índice DVOL de BTC y ETH, diario desde 03/2021; 26/12/2026; probada sin ventaja) y la prima de Coinbase (velas de 1 h de BTC y ETH en Coinbase USD y en Binance USDT desde 2018; 27/12/2026; probada sin ventaja), con `src/externo.py`; además, una sola vez, el historial de noticias de CryptoPanic (número de noticias y votos de los usuarios por día y moneda, 2017–12/2025, dataset CC0 de github.com/soheilrahsaz/cryptoNewsDataset) en `data/externo/cryptopanic_diario.csv`, con el flujo «Historial de noticias CryptoPanic» y `scripts/cryptopanic_diario.py` (17/12/2026; probado sin ventaja). El flujo «Datos externos» los descarga sin ejecutar la academia (a mano, y solo las noticias cada 4 h, porque GDELT limita las descargas desde GitHub). Ningún agente los usa aún: sirven para la fase 4b (¿dan ventaja de 1–4 días fuera del entreno?).
   - **gestión activa de la operación** (sin apalancamiento): empezar con media posición y completarla si va a favor, subir el stop al precio de entrada al ganar un 2–5 %, acercar el stop si la operación no avanza en 1–7 días y ajustar el stop cada vez más cuanto más gana.
   Tras un stop o un objetivo, no vuelve a entrar hasta que aparezca una señal de entrada nueva.
4. **Elige (2022–2023):** compara su mejor estrategia conocida con la suya en dos años que no usó para ajustar nada y se queda con la que funciona mejor.
5. **Examen (2024–2025):** opera sin tocar nada. Aprueba si gana al menos un 10 % tras comisiones, hace 8 operaciones o más, no cae más de un 40 % y no opera igual que otro agente. Además se guarda su **ventaja frente al azar** (`azar`, z en 2022–23 y 2024–25: si sus momentos de entrada ganan a hacer las mismas operaciones en fechas al azar; > 1,65 = gana al azar). Por ahora es informativa.
6. **Simulado:** los aprobados operan 90 días con 100 € ficticios y precios reales. Si caen más de un 25 % se retiran; si acaban con +5 % o más quedan **listos para dinero real** y siguen operando en simulado.

El primer día nacen 100 agentes; después, 10 nuevos cada día, para que siempre haya alumnos buscando un nuevo ganador.

## Equipos (lo principal)

- Un **equipo** es un grupo de agentes (pueden ser de BTC, ETH, SOL, XRP y oro a la vez) que comparte **una sola cartera de 100 € ficticios**.
- Cómo se forman (`src/equipos.py`), automáticamente:
  1. Pasan **todos los agentes que ganaron dinero** (tras comisiones) en su examen de 2024–25 (sin clones).
  2. Con ellos se forman equipos usando **los 3 últimos años cerrados (2023–25)**, empezando siempre por el mejor agente en corto (laboratorio 08/12/2026: con 3 años ganan más que con 4–5 y cumplen igual): los que más ganan cumpliendo las condiciones (`objetivo_equipo`: ganar más de la mitad de las semanas, al menos un 10 % al año y no caer más de un 25 %), con cada **grado de prudencia** y cada forma de repartir.
  3. Cada equipo hace la **prueba de 2026** (enero–hoy).
  4. Se queda el **podio**: Halcón (1º), Lobo (2º) y Tortuga (3º); primero los que cumplen las condiciones en 2026, luego los que más semanas ganan y, entre parecidos, el que más gana.
- **Todos buscan ganar lo máximo.** La prudencia solo cambia cómo priorizan: cada agente estima, para su operación abierta, la probabilidad de que acabe ganando y cuánto suele ganar (con su historial y el tipo de mercado); el dinero va primero a las operaciones con más probabilidad^prudencia × ganancia (1 = nada conservador, 3 = muy conservador).
- **Cuánto dinero a cada operación — BOLSA COMÚN (desde el 06/12/2026, pedido de Abril, `BOLSA` en `src/equipos.py`):** nadie guarda reserva; el dinero es de la bolsa del equipo. Cuando un agente abre una operación a favor de la tendencia, el equipo coge de la caja libre la parte que arriesga un 2 % (Halcón), 1,5 % (Lobo) o 1 % (Tortuga) de la cartera hasta el stop (× 0,75 / 1 / 1,5), sin pasar de un tope del 30, 45 o 60 % por operación; primero las de más probabilidad × ganancia. El equipo sale cuando el agente cierra, cuando la tendencia la bloquea o, **si a los 4 días no va ganando**, la corta (las que ganan siguen; hasta el 10/12/2026 eran 7 días: con la ventana de 3 años, 4 días hace cumplir a muchos más equipos en el año bajista 2022 —3 → 11 de 18— sin perder en 2023; `BOLSA_PLAZO`). Lo que vuelve espera en USDC para la siguiente oportunidad. Desde el 16/12/2026 el equipo entra el mismo cierre en que el agente da la orden, aunque sea en la última vela del día (antes esperaba al día siguiente y perdía el primer día de las operaciones de los agentes diarios; `ENTRADA_SIGUIENTE`: en 2019–23 cumplen 78 → 80 de 90 equipo-años y 2023 pasa de +26 a +54 %). En 2018–23 los podios que cumplen las condiciones pasan de 167 a 196 de 360 (2022: de 1 a 29; 2023: de 18 a 25), con menos caída; a cambio gana menos en los años muy alcistas (2021: +68 % → +49 %). Con `BOLSA = False` vuelve el reparto de antes:
- *(Reparto de antes, hasta el 05/12/2026)* hay 18 formas de repartir (*prioridad*: más dinero a más probabilidad × ganancia, con un tope por agente; *medio Kelly*: la parte de la cartera según probabilidad, lo que gana si acierta y lo que pierde si falla; cada una con distintas reservas y topes). Desde el 09/11/2026 el equipo **no apuesta por una sola**: cada día reparte la **media de las 18** (`REPARTO_MEDIO` en `src/equipos.py`). En las pruebas de 2019–23 así cumplían las condiciones más equipos fuera del año con que se formaron (606 → 676 de 1.080; podios 110 → 126 de 180) y caían menos. Las 18 formas siguen sirviendo para buscar combinaciones de agentes distintas.
- **Máquina del tiempo** (idea de la "day-trader-skill"): para cada operación abierta se repite 2.000 veces lo que podría pasar después, juntando al azar movimientos reales de los últimos 30 días, y se mira cuántas veces llega al objetivo antes que al stop. Desde el 03/11/2026 es **solo informativa**: el equipo reparte con la probabilidad de su historial, porque en las pruebas de 2019–23 así cumplían las condiciones más equipos (`PESO_MAQUINA` en `src/equipos.py`).
- **¿Suerte o habilidad?** A los mejores candidatos se les calcula la **probabilidad de cumplir las condiciones en 3 meses** (miles de trimestres hechos con sus semanas reales mezcladas al azar) y se les hacen **ataques** en 2026: pagar el doble de comisiones, entrar una vela más tarde y quitarles su mejor mes. Se prefieren los que siguen ganando.
- **Filtro de tendencia:** el equipo solo da dinero a una compra si el precio de su mercado va por encima de su media de 50 días **y esa media sube** (comparada con hace 10 días); a un corto, si va por debajo y la media baja. Si no, la operación sigue en el agente pero el equipo espera fuera y reparte ese dinero entre los demás.
- **Asegurar la mitad:** cuando una operación de un agente ya gana un 10 %, el equipo vende la mitad de su parte (esa mitad queda asegurada en efectivo) y deja correr la otra mitad hasta que el agente cierre. Desde el 05/11/2026 (`ASEGURAR_GANANCIA` en `src/equipos.py`): en las pruebas de 2019–23 los podios cumplían las condiciones más veces (91 → 104 de 180) y ganaban más semanas.
- **El dinero que el equipo no reparte espera en USDC** (como en Bitvavo), así que su valor en euros sigue el cambio USDC/EUR igual que el de los agentes (desde el 07/11/2026, `DINERO_USDC` en `src/equipos.py`).
- **Mover dinero entre agentes** del equipo cuesta lo mismo que pagan los agentes en los pares USDC (comisión 0,05 % + deslizamiento 0,03 % = 0,08 % de lo movido; antes se contaba un 0,2 %, que era el coste en euros). Desde el 14/11/2026 (`COSTE_REPARTO_USDC` en `src/equipos.py`); el simulado en vivo hasta el 13/11 se mantiene como estaba.
- Una semana solo es buena si el equipo **gana**; igual o pérdidas = mala.
- **Cada lunes** se repite todo con los agentes que haya: si uno nuevo lo hace mejor, entra en el equipo; el dinero de cada puesto del podio sigue.

## Escalera (stop y objetivo que suben juntos)

- Idea de Abril: al entrar, stop a 1 escalón por debajo y objetivo a 2 por encima (por ejemplo con escalones del 1 %: entra a 100, stop 99, objetivo 102). Cada vez que el precio sube un escalón, **stop y objetivo suben uno** (a 101: stop 100, objetivo 103; a 102: stop 101, objetivo 104…). Si sigue subiendo, el agente sigue dentro; si se da la vuelta, sale con la ganancia ya asegurada. Solo cobra el objetivo si el precio salta de golpe más de un escalón.
- Es una pieza más del genoma (`escalera`: 1 %, 2 %, 3 % o 5 %): los agentes la prueban y se quedan con ella si les funciona en sus exámenes.

## Agentes de ruptura con volumen (desde el 12/12/2026)

- 8 agentes fijos (`src/ruptura.py`), uno de alza y uno de corto en BTC, ETH, XRP y SOL, en velas de 4 h. **Alza:** compra cuando la vela cierra por encima del máximo de las 20 anteriores con 1,5 veces el volumen normal. **Corto:** vende en corto cuando cierra por debajo del mínimo de las 20 anteriores con 2,5 veces el volumen. Mantienen 3 días o salen si pierden un 5 %.
- Reglas elegidas solo con 2018–21. Es el **primer tipo de agente que gana a entradas al azar fuera del entreno** (los dos lados juntos: z +2,2 en 2022 y +1,7 en 2023; los 95 agentes de la fábrica están en z ≈ 0). Acierta menos de la mitad de las veces, pero gana más cuando acierta de lo que pierde cuando falla.
- No pasan por la fábrica: se crean solos (`Academia.ruptura_agents`), se examinan como el resto, entran directos en simulado y son candidatos a equipo. Su corto no lleva el filtro de 200 días de los gemelos (se probó así); en el equipo sí pasan por el filtro de tendencia. Con `"ruptura_volumen": false` en `config.json` no se crean.
- En el banco a fecha 2019–23 los equipos los eligen como su corto (sobre todo ETH ↓ y SOL ↓): equipo-años que cumplen 83 → 87 de 90; 2022 13 → 16 de 18 y +23 → +45 %; 2023 18 de 18 y +26 → +28 %, con menos caída. Ganan menos en 2019 (+54 → +40 %).
- **(12/12/2026 21:05) + 4 de alza en velas de 1 h** («Ruptura 1h BTC ↑»…): compra cuando la vela de 1 h cierra por encima del máximo de las 168 anteriores (7 días) con 3 veces el volumen normal; mantiene 3 días, sin stop. Elegida solo con 2018–21 (`experimentos/banco/ruptura_1h.py`); gana al azar en 2022 (z +1,7) y 2023 (z +1,5), también entrando 1 h tarde. En el banco a fecha 2019–23 (con los 8 de 4 h ya dentro): 2022 +45 → +55 % (caída 19 → 15 %, meses en verde 7,8 → 8,6 de 12), 2023 +28 → +29 %; con la regla vecina (volumen 2×) 2022 +54 % y 2023 +38 % y 89 de 90 cumplen. El corto en 1 h no gana al azar (no se usa). Como el resto de agentes de 1 h, en dinero real necesitaría un ejecutor que actúe cada hora.

## Vigía de desplomes (desde el 31/12/2026, en simulado y aparte)
Cartera ficticia propia de 100 € (`src/vigia.py`, estado en `state/vigia.json`) que **mira el mercado cada hora** (desde el 01/01/2027 con su propia tarea `vigia.yml` + `scripts/vigia_bucle.py`: se queda ~5 h 35 min mirando a las :07 de cada hora y se vuelve a lanzar, porque GitHub solo hacía ≈ 1 de cada 7 programadas «cada hora»; `state/vigia.json` → `miradas` guarda las últimas 48) en 14 cripto con velas EUR de Bitvavo (BTC, ETH, XRP, SOL, ADA, ATOM, AVAX, DOGE, DOT, ETC, LINK, LTC, TRX, XLM; los que Bitvavo no tenga se saltan). Si una cae más de un 15 % en 24 h y su cierre de ayer está bajo la media de 50 días, compra el 5 % del valor (tope 30 % abierto) y vende a las 24 h. **Desde el 01/01/2027 (15:05) también compra con una caída de más del 10 % si al menos 7 de las 14 caen más de un 10 % a la vez** («amplitud»: los desplomes de todo el mercado rebotan, los de una sola cripto no; cada operación guarda su `motivo`). Elegida con las 14 cripto en 2018–21 y validada en 2022–23 (ver `experimentos/registro.md`, 31/12): el rebote tras un desplome dura horas, por eso no la puede hacer la ejecución diaria. Aún no usa el dinero de los equipos; medida en 2019–23 usando la caja parada de los equipos, con la amplitud cumplen la meta 84 de 90 equipo-años (77 sin vigía; 2022 +67 % en vez de +53 %). La tarea recarga `src/vigia.py` antes de cada mirada, así los cambios cuentan al momento.

**Libro de órdenes grabado desde el 02/01/2027** (`src/libro.py`): en cada mirada de la vigía se guarda, para las 14 cripto, cuánto dinero espera en el libro de órdenes de Bitvavo para comprar y para vender cerca del precio (±0,5/1/2/5 %) y el desequilibrio entre ambos, en `data/libro/libro_AAAA-MM.csv`. No hay historial gratis, así que se graba para probar dentro de unos meses si avisa del movimiento de las horas siguientes.

## Gemelos en corto

- Cada agente aprobado (que solo compra) tiene un **gemelo** que hace lo mismo **vendiendo en corto, y solo cuando el mercado está en tendencia bajista** (precio bajo su media de 200 días). Así, cuando baja, también hay agentes que pueden ganar.
- Se le examina donde importa: en 2022–23 (con el año bajista 2022) tiene que ganar al menos un 10 %, y no puede caer más de un 40 % (`gemelos_corto` en `config.json`). Los aprobados pueden entrar en los equipos aunque pierdan en los años alcistas.
- Los equipos tienen entre **3 y 6 agentes**, con **como mucho 2 del mismo mercado** (BTC, ETH, SOL, XRP u oro), para repartir el riesgo.

## Hijos

- Solo el 30 % de los agentes nuevos son hijos (`fabrica.parte_hijos`); el resto empieza de cero, para que siempre se prueben cosas distintas. Los hijos parten también de las reglas de los 2 que más ganan en simulado (mismo mercado, temporalidad y tipo; si su mercado aún no tiene ganadores, de otro mercado).
- **Un hijo solo se queda si supera a su padre** en las pruebas (2024–25 y 2026 seguidos). Los que operan exactamente igual que otro agente se descartan.

## Avisos para Abril

- `avisos/avisos.json`: solo cosas importantes que Abril tiene que decidir o hacer. El panel las muestra arriba.
- Una revisión diaria (Claude) comprueba si las condiciones (comisiones, tipo de órdenes, mercados, reglas de equipos y objetivos) siguen siendo las mejores y, si hay algo que permitiría ganar más, lo explica ahí para decidirlo juntas.

## Operadores diarios

Una parte de los agentes nuevos (30 %; era el 70 % hasta el 03/12/2026, cuando el laboratorio la bajó porque ninguno aprobaba) son **operadores diarios**: su objetivo es **acabar cada semana en positivo tras comisiones**, mejor si es +1 % o más (`objetivo_semanal_pct`). No tienen que operar cada día.

- Tienen **tres estrategias**, una para cada tipo de mercado (alcista, lateral y bajista), y un **detector de régimen** que decide cuál toca usar. En mercado bajista, como solo se compra al contado, pueden buscar rebotes cortos o quedarse en euros.
- Operaciones **cortas**: como mucho de 1 a 5 días, con velas de 1 o 4 horas. Pueden usar también condiciones de **hora del día y día de la semana** (estacionalidad).
- Se puntúan **semana a semana**: qué parte de las semanas acaba en positivo, cuántas llegan al +1 %, cuántas acaban en negativo, la ganancia media semanal y la peor semana.
- **Filtro anti-suerte**: tras inventar su estrategia se prueban 6 versiones con pequeños cambios en 2022–23; si la mayoría deja de ganar, se considera suerte y suspende.
- Exámenes: 2024–25 y 2026 con exigencias semanales (ver `operadores_diarios` en `config.json`).
- El panel muestra la **semana del equipo**: lo que ganan o pierden entre todos los agentes en simulado, semana a semana y ayer.

## Varios mercados, cortos y órdenes limitadas

- **USDC** (desde el 24/10/2026): se opera en los pares contra USDC de Bitvavo (0,05 % por orden en vez de 0,15–0,25 %). Pasar de euros a USDC cuesta 0,10 % una vez y todo se cuenta en euros con el cambio USDC/EUR de cada día, así que si el dólar baja frente al euro se nota. `cotizar_en_usdc` y `usdc` en `config.json`.
- **Mercados:** BTC, ETH, SOL y XRP en Bitvavo y, desde el 13/12/2026 (decisión de Abril), **oro** con PAXG (1 token = 1 onza de oro), que Bitvavo no tiene: sus velas vienen de Binance (PAXG/USDT, desde 09/2020; `data/paxg_usdt_1d.csv` y `data/paxg_usdt_1h/`, pasadas a euros con el cambio USDC/EUR) y sus agentes pagan las comisiones de Binance (0,10 % por orden + 0,05 % de deslizamiento; Kraken cobra 0,20–0,40 %) con `config.json` → `activos` → `PAXG-EUR` → `comisiones`. Para dinero real se operaría el oro en Binance (o Kraken) además de Bitvavo. Todos entrenan con los mismos años (2018–21); SOL, que no existía entonces, entrena con la historia de ETH y hace la validación y los exámenes con la suya; el oro entrena con su propia historia (09/2020–2021, `entreno_con: propio`) porque ninguna cripto se le parece. El reparto de los equipos (bolsa común, riesgo por operación, prudencias, como mucho 2 por mercado, 1 corto) es el mismo con 5 mercados. Cada agente nace especializado en uno solo y estudia las ideas de internet de ese mercado (o las generales).
- **Ventas en corto sin apalancamiento** (todos los agentes: los clásicos pueden ser de compra o de venta en corto, y los operadores diarios eligen según el tipo de mercado): ganan cuando el precio baja, aplicando sus reglas al gráfico "dado la vuelta" y pagando el interés por hora del préstamo. Bitvavo las permite desde la app pero **todavía no por API** (dice que lo añadirá): se guarda qué agentes las usan (`usa_cortos`) para revisarlo al pasar a dinero real. Se apagan con `permitir_cortos: false`.
- **Órdenes limitadas:** cada orden se pone al precio del último cierre (comisión 0,15 % en vez de 0,25 % y sin deslizamiento). Si el precio no la cruza en la vela siguiente, se ejecuta a mercado.
- **Herencia:** los agentes nuevos parten también de las reglas de los que ya van ganando en simulado (mismo mercado y temporalidad), y las mejoran.
- **Condiciones del equipo** (`objetivo_equipo`): ganar más de la mitad de las semanas, al menos un 10 % al año y no caer más de un 25 %; para dinero real, repetirlo en simulado durante 3 meses.

## Informe mensual
El día 1 de cada mes te llega un aviso y el panel muestra el informe del mes anterior:
- Cuánto ganó o perdió cada agente y cuántas operaciones perdió.
- **Qué combinación habría ganado más** con el mismo dinero (a toro pasado).
- **Quién amortiguó las pérdidas de quién:** "Elena perdió 3 operaciones (−11,90 €). En esos días Vera ganó +3,20 €: con Vera activada habrías perdido 3,20 € menos".
- **Agentes que se mueven igual**, porque tener varios así no reparte el riesgo.
- **Recomendación para el mes siguiente:** la combinación que mejor equilibra ganancia y caídas en los últimos 3 meses (no solo el último), sin juntar agentes que hacen lo mismo. Te dice a quién activar y a quién pausar.

**Tu cartera** son los agentes listos que no has pausado. Para pausar o reactivar, edita `config.json` → `cartera.pausados` (por ejemplo `["Marcos", "Sara"]`) o pídemelo.

Nada pasa a dinero real solo. Esa parte está sin hacer a propósito: se activará cuando tú lo decidas.

---

## Puesta en marcha
La forma fácil: conecta GitHub a Claude y pídele que lo instale. Si lo haces tú:

1. **Repositorio:** en github.com, **+ → New repository**, nombre `academia-agentes`, **Public**, **Create repository**. Sube todo el contenido de esta carpeta, incluida `.github`.
2. **Permisos:** Settings → Actions → General → Workflow permissions → **Read and write permissions** → Save.
3. **Avisos al móvil (opcional):** instala la app **ntfy**, suscríbete a un canal con un nombre difícil de adivinar (p. ej. `academia-7f3k9q2`) y guárdalo en Settings → Secrets and variables → Actions → New repository secret con el nombre `NTFY_TOPIC`.
4. **Panel:** Settings → Pages → Deploy from a branch → `main` / `/docs`. Quedará en `https://TU-USUARIO.github.io/academia-agentes/`. En el iPhone: Compartir → Añadir a pantalla de inicio.
5. **Primer día:** Actions → Academia diaria → Run workflow. El primero tarda más (crea 100 agentes y descarga años de velas por horas). Después se ejecuta solo cada noche.
6. **Kronos:** Actions → Rellenar histórico de Kronos → Run workflow, y repítelo hasta que el panel muestre las previsiones de Kronos al 100 %. Por defecto se calculan para velas diarias y de 4 horas (unas 22.000 previsiones desde 2018: varias tandas de 5 horas). Hasta llegar al 90 % los agentes estudian sin Kronos; los que nazcan después ya pueden usarlo.

## Ajustes (`config.json`)
| Ajuste | Qué hace |
|---|---|
| `comision_pct`, `deslizamiento_pct` | Coste de cada compra o venta (Bitvavo: 0,25 % en el nivel inicial) |
| `entreno`, `validacion`, `examen` | Años de cada fase |
| `aprobar_examen`, `simulado` | Mínimos para pasar de nivel |
| `fabrica.primera_promocion`, `agentes_nuevos_por_dia` | Cuántos agentes nacen |
| `fabrica.temporalidades` | Peso de cada temporalidad al crear agentes (`1d`, `4h`, `1h`) |
| `fabrica.poblacion_inventor`, `generaciones_inventor` | Cuánto se esfuerza cada agente al inventar |
| `cartera.pausados` | Agentes que no quieres en tu cartera |
| `informe_mensual` | Meses que mira la recomendación y tamaño de las combinaciones |

## Probar en tu ordenador
```
pip install numpy
python run_daily.py --sin-kronos
```

## Antes de pasar a dinero real (revisar el día que se decida)
- **Cortos:** comprobar si Bitvavo ya permite margin/cortos por API; si no, los agentes con `usa_cortos` no pueden operar solos.
- **Órdenes limitadas:** la ejecución real debe ponerlas igual que el simulador (al último cierre y, si no se llenan, a mercado).
- **Ejecutar cada hora:** el simulador calcula a los agentes de 1 h y 4 h como si actuaran cada hora. Si con dinero real solo actuaran una vez al día (como la ejecución diaria de GitHub, que además arranca 1–8 h tarde), el equipo cumpliría mucho menos (laboratorio 09/12/2026: podios 191 → 104–153 en 2018–23). Los diarios sí aguantan ese retraso. Hará falta un ejecutor horario fiable.
- **Repositorio privado** antes de conectar la cuenta, y la clave de la API de Bitvavo solo en GitHub Secrets, nunca en el código.
- Revisión de seguridad completa (clave de Bitvavo, permisos, repositorio) antes de conectar la cuenta.
- Empezar con poco dinero y solo con el equipo que cumpla el objetivo semanal durante 3 meses.

## Cosas a tener en cuenta
- **Muchos agentes, muchos aprobados por suerte.** Con 100 alumnos alguno aprobará por casualidad. Por eso el simulado en vivo es el filtro que cuenta, y el informe mensual sigue vigilando a los listos.
- **Inventar es fácil; inventar algo que funcione fuera del entreno, no.** Por eso la estrategia propia solo se elige si gana a la conocida en 2022–23, años que el agente no usó para ajustarla.
- **Velas de 1 hora = más operaciones = más comisiones.** Muchas estrategias rápidas mueren por eso. No se incluyen velas de 15 minutos: con las comisiones de Bitvavo casi nunca salen a cuenta.
- **Kronos pudo ver 2024–25 al entrenarse.** El modelo se publicó en 2025, así que los exámenes de agentes que usan Kronos pueden salir mejor de lo que son. Para ellos, solo el simulado en vivo es fiable.
- **Los stops se comprueban al cierre de cada vela** (cada hora, 4 horas o día según el agente), no en cada movimiento del precio.
- **La recomendación del informe no es una garantía.** Lo que mejor fue en los últimos meses puede no serlo el siguiente.
- Esto no es asesoramiento financiero. Resultados pasados no garantizan resultados futuros.
