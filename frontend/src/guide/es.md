# Guía de uso

Esta calculadora convierte la lista de cables de un tablero de control en minutos de trabajo por unidad, las unidades por semana que cada área puede hacer, las personas que pide una demanda y el cable, las terminales y los cinchos por unidad. Busca una estimación muy buena y realista a partir de buenos valores por defecto, no una cifra exacta, y cada número muestra de dónde viene.

La calculadora se basa en métodos publicados, y sus resultados se han comparado con un estudio publicado. Cada valor por defecto es un punto de partida: un Usuario avanzado o un Administrador puede cambiar cualquiera para que se ajuste a su taller.

## La barra superior y las pestañas

La barra de arriba nombra la calculadora y muestra **API conectada**, o **API no disponible** cuando su backend no responde; vuelve a revisar cuando usted regresa a la página. Sus interruptores se guardan en este dispositivo: **ft / m** (pies o metros) para cada longitud que muestran las pantallas y las exportaciones, **EN / ES** para el idioma, **Oscuro** y **Movimiento**, que empieza apagado cuando el dispositivo pide menos movimiento; apagado, nada en la página se mueve solo: ni el resaltado de medio segundo cuando cambia la respuesta, ni el desplazamiento suave, ni la barra que se desliza. En los teléfonos más angostos, **ft / m** pasa a la fila de pestañas.

Las pestañas son **Esta semana**, **Calcular**, **Resultados guardados**, **Ajustes**, **Cuentas** y **Guía**. Un Lector no tiene la pestaña **Calcular**, y solo un Administrador tiene **Cuentas**. Junto a las pestañas la aplicación dice quién la usa: "Modo individual: usted es Administrador", o su nombre y rol en modo de equipo, con **Cerrar sesión**. Si la página no puede conectarse con su backend, lo dice: revise que esté en marcha y vuelva a cargar la página.

## Esta semana

La aplicación abre en **Esta semana**, para cada rol, con una pregunta: "¿Puede mi cuadrilla armar N unidades esta semana?", que dice "¿Puede mi cuadrilla armar las unidades de esta semana?" mientras no se escribe un número, y siempre para un Lector. Pide tres cosas: **La lista de cables del trabajo** (pegada, o un archivo con **Elegir un archivo**, con **Longitudes de ruta en** pies o metros), **Unidades esta semana** y **Personas en cada área del taller**, el mismo número en cada área del taller del método (formboard y panel, o solo panel); Ingeniería se queda con su ajuste. En blanco, **Unidades esta semana** y **Personas en cada área del taller** toman el valor por defecto que muestran en gris, del ajuste **Valores por defecto para una corrida**. Lo demás sale de los ajustes actuales, como un campo en blanco en **Calcular**, el planeador completo, y da las mismas cifras. En esta pantalla no se elige tipo de producto, método, etiquetado, corte, año del plan ni cuadrilla.

Un Lector no ve campos: una nota dice que un Creador, un Usuario avanzado o un Administrador captura el trabajo, y **Abrir resultados guardados** lleva ahí.

## La muestra de Esta semana

Primero sale la muestra (1 unidad, 3 personas) en punto a punto y con una cuadrilla con experiencia, los suyos propios, con una nota de dónde viene, hasta que algo cambie; luego la nota dice "El sistema se puede configurar para adaptarse a sus propios requisitos y a las condiciones de su taller." **Empezar mi propia lista** la limpia; **Volver a la muestra** la regresa. Un trabajo suyo usa el método que fija un Usuario avanzado o un Administrador, como este ejemplo en formboard, y la cuadrilla en aprendizaje salvo que elija otra.

## La respuesta de Esta semana

La respuesta es **Unidades por semana que su cuadrilla puede armar**, en el área que limita, con las personas que la demanda pide ahí. Debajo, "Sí" con las unidades por semana que sobran, (unidades por semana en el límite) − (demanda), o "No" con las que faltan, (demanda) − (unidades por semana en el límite). Justo en la demanda dice "Sí, justo: no sobra nada.", y si falta menos de 0.01, "No: falta menos de 0.01 unidades por semana." Si faltan, una línea dice si más personas en esa área del taller la suben, o si Ingeniería marca el ritmo. Luego la condición en que vale y **Cada área**: unidades por semana, horas por unidad, horas por persona a la semana y personas necesarias, con el límite marcado **Límite** e Ingeniería "con su ajuste". La pantalla usa el año en curso; este ejemplo, 2027.

```simple
Lista de cables: muestra
Método: formboard
Unidades esta semana: 2
Personas en cada área del taller: 3
Año del plan: 2027
Esperado unidades por semana en el límite: 1.42
Esperado unidades por semana que faltan: 0.58
Esperado personas necesarias en el área de formboard: 4.3
```

## Antes de que Esta semana tenga respuesta

Mientras no hay lista de cables, la tarjeta de respuesta dice "Pegue una lista de cables para ver las unidades por semana". Unas **Unidades esta semana** o unas **Personas en cada área del taller** que no son un número detienen la respuesta, y la tarjeta las nombra. Si ninguna área tiene personas para sacar una cifra, la tarjeta dice "Ninguna área tiene personas para calcular las unidades por semana."

## Ver cómo se calcula

**Ver cómo se calcula**, cerrado al principio, lista **Lo que usa** (el tipo de producto y el método, el año del plan, las horas por persona a la semana, las personas de Ingeniería, la eficiencia meta, la cuadrilla, los métodos de etiquetado y de corte y las unidades del trabajo) y cada paso con los números de esta semana. Su último botón, **Abrir el planeador completo**, lleva este trabajo a **Calcular**, para el material, las líneas de trabajo, el arranque, guardar y exportar.

Un trabajo suyo en un tipo de producto que aún no tiene método se detiene: un Usuario avanzado o un Administrador lo elige en el planeador completo, que **Abrir el planeador completo** abre con el trabajo; a los demás se les dice quién lo fija.

## Calcular una lista de cables

Abra **Calcular**. Abre con los datos que guardó la última vez, sin los cambios de una sola corrida; la primera vez trae una muestra: un gabinete de control de 500 cables con la forma del gabinete promedio de un estudio publicado, con su nota. Pulse **Empezar la mía** para limpiarla, o **Cargar la muestra** para verla de nuevo. **Limpiar**, que solo aparece mientras hay algo suyo que limpiar, vacía sus datos después de preguntar "¿Limpiar todos los campos?": **Limpiar** o **Seguir editando** (Escape, o sacar el foco de la pregunta, también los conserva).

Cargar la muestra o abrir un trabajo de **Esta semana** sobre sus propios datos, o limpiarlos, muestra una nota con **Deshacer** durante 5 segundos. Se queda mientras el puntero o el foco están en ella; Escape o su siguiente cambio la cierran.

La respuesta, las unidades por semana en el área que limita, se actualiza mientras escribe. Nada se guarda hasta que pulse **Guardar**.

## La guía paso a paso

El interruptor **Guía paso a paso**, que en una pantalla angosta dice **Guía**, está **Activa** o **Apagada**, se guarda en este dispositivo y empieza activo. Muestra una línea con lo que sigue: en la muestra sin cambios, cambiar cualquier valor o pulsar **Empezar la mía**; luego pegar la lista o elegir un archivo, corregir un problema, elegir un método (o, quien no puede, pedirlo a un Usuario avanzado o a un Administrador) o pulsar **Guardar**. Después de **Guardar** dice que las exportaciones están debajo de la respuesta y que cualquier cambio inicia una nueva respuesta por guardar.

## Los campos de Calcular

En **El tablero**, solo se necesita la **Lista de cables**, marcada con una estrella; es una tabla de celdas (abajo). El tipo de producto, la demanda, el año del plan, las personas, los métodos de etiquetado y de corte, la cuadrilla y las unidades del trabajo muestran su valor por defecto en gris (una lista lo muestra como su primera opción, "Por defecto (…)"), y uno en blanco lo toma; el resultado los lista en **Con valores por defecto**. Las elevaciones y los puentes estimados dicen "De la lista de cables" y no toman valor por defecto: en blanco, salen de la lista, como se explica abajo.

Bajo la lista van **Nombre de esta corrida**, **Tablero o producto** y **Descripción** (siguiente sección), luego **Tipo de producto**, **Demanda, unidades por semana**, **Año del plan** (en blanco toma el año en curso), un campo **Personas** por cada área del método del tipo de producto, **Elevaciones estimadas**, **Puentes estimados**, **Método de etiquetado**, **Método de corte**, **Cuadrilla** y **Unidades en este trabajo**.

## Nombrar la corrida

**Nombre de esta corrida** (en blanco se lee "Corrida sin nombre", hasta 200 caracteres) nombra el resultado en **Resultados guardados**. **Tablero o producto** (su indicación en gris dice "Para qué son los números") y **Descripción**, una línea corta cada uno (hasta 120 y 240 caracteres), dicen para qué son los números: la respuesta y cada informe los nombran, o dicen que la corrida no nombra ninguno; no toman valor por defecto y nunca cambian un número. La muestra llena los suyos; al pegar, escribir o elegir una lista de cables propia se borran los que aún tienen las palabras de la muestra, y se quedan los que usted escribió.

## La lista de cables

Una fila por cable, o por grupo de cables iguales con una cantidad: dispositivo, punto y tipo de terminal de origen; dispositivo, punto y tipo de terminal de destino; calibre, color, cantidad, longitud de ruta dentro y fuera del tablero, grupo y, si quiere, un submazo y un nivel. Una fila a JUMPER es un puente, una a GND una tierra, y un tipo de terminal BARE es una punta sin terminal. Una cantidad en blanco cuenta como 1.

Las elevaciones salen de la columna Level de la lista, una por cada nivel distinto; sin ella, de **Elevaciones estimadas**; luego del ajuste de distribución de montaje del tipo de producto; si no, 0, con una advertencia donde el método cuenta elevaciones. Los puentes son las filas a JUMPER; si no hay ninguna, **Puentes estimados**.

## Pegar o elegir la lista

La primera línea lleva los encabezados, en cualquier orden. Necesita al menos Dispositivo de origen, Dispositivo de destino, Calibre, Cantidad y Ruta dentro, como en la tabla o en inglés (From device, To device, Gauge, Qty, Route inside); la aplicación nombra los que falten. Se leen también formas cortas (Origen, Destino, Cant, From, AWG, Inside). 2,5 se lee 2.5; 1,200, que puede ser de miles o decimal, y una ruta menor que cero detienen la respuesta. Pegue una lista completa, con los encabezados en su primera línea, desde una hoja de cálculo (separada por tabuladores, leída así cuando la primera línea tiene un tabulador) o como texto CSV; va a la corrida tal como se pegó. O pulse **Elegir un archivo**: CSV, TXT o TSV, o XLSX, del que se lee la primera hoja. **Archivo: nombre** muestra el archivo en uso; **Usar texto pegado** regresa a la lista que tenía la tabla antes del archivo.

**Longitudes de ruta en** fija la unidad de la lista, pies o metros. Una lista nueva sigue el interruptor **ft / m** de arriba; una lista ya escrita conserva su unidad. El cálculo corre en pies, porque los estándares de tiempo son por pie.

## Trabajar en la tabla

La tabla muestra cada fila de la lista como la lee la corrida: Dispositivo de origen, Dispositivo de destino, Calibre, Cantidad y Ruta dentro, y las otras nueve en **Más columnas** (**Menos columnas** las oculta). El número de fila y el Dispositivo de origen se quedan a la izquierda cuando la tabla se desplaza de lado, también en un teléfono. Escriba en cualquier celda, o pegue en la celda con el foco un bloque de celdas copiado sin encabezados; se agregan las filas que hagan falta. **Agregar una fila** agrega una; seleccione una fila por su número y **Quitar una fila** la quita. Una celda cambiada hace suya la lista: la corrida lee la tabla como texto, las mismas filas con esa sola celda cambiada. Una celda por revisar se ve en rojo, y la lista bajo la tabla nombra su fila, su columna y el motivo: un número que no se puede leer, una coma que puede ser de miles o decimal, o una ruta menor que cero, cada uno de los cuales detiene la respuesta, o sin calibre, sin dispositivo en ningún extremo o una cantidad de 0 o menos, que dejan la fila fuera.

## Lo que la lista rechaza o ignora

Se rechaza un texto pegado o un archivo de texto de más de 10,000,000 caracteres; también un XLSX de más de 5 MB, o que se expande a más de 50 MB, y una lista de más de 20,000 líneas, o con una línea llena después de su línea 100,000, contando las líneas en blanco (después de ella, la primera línea en blanco termina la lista). Las filas vacías y las que no tienen calibre, ni dispositivos, o tienen cantidad 0 o menos aparecen como ignoradas.

## Cuando la respuesta se detiene

Si un campo no es un número, o la lista de cables no se puede leer, la respuesta se detiene y el panel dice por qué en "La respuesta se detuvo. Corrija esto:"; la respuesta vuelve en cuanto se corrige. Una corrida también se detiene hasta que su tipo de producto tenga método, punto a punto o formboard: un Usuario avanzado o un Administrador lo elige ahí mismo; los demás leen "Pida a un Usuario avanzado o a un Administrador que lo fije." Si los ajustes en uso tienen un valor que el cálculo no puede usar, como un cero, la respuesta lo dice, y un Usuario avanzado o un Administrador revisa los ajustes distintos de los valores por defecto.

## La tarjeta de respuesta

La tarjeta de respuesta va primero: **Unidades por semana, en el área que limita**, luego el área que limita y las personas que la demanda pide ahí. Una barra y su línea ponen la demanda contra esa capacidad; la tarjeta toma un aspecto de advertencia cuando la demanda la pasa. La tarjeta nombra el tablero o producto, lleva la nota de la muestra mientras la muestra no cambie y, cuando sale de la vista, queda como una barra delgada arriba; al tocar la barra, la tarjeta vuelve. Tras un cambio, su nota es la línea sobre adaptar el sistema, como en **Esta semana**. **Ver el cálculo** abre el cálculo y lo lleva ahí. **Guardar** conserva el resultado ("Guardado como resultado N."), y luego dice **Guardado** hasta que algo cambie.

## El panel Áreas

Sin lista de cables, la tarjeta la pide, y **Áreas** espera una respuesta. Junto a la tarjeta, **Áreas** muestra cada área como un recuadro: sus unidades por semana, horas por unidad y personas necesarias, con el límite marcado **Límite**. Debajo, **Una unidad lleva**: cable, en pies o metros según el interruptor, terminales, cinchos y minutos de trabajo, y para Usuario avanzado y Administrador el costo.

## Cómo se calculan los minutos

Cada línea de trabajo es (conteo) × (minutos por ocurrencia) × (1 + ((tolerancia) ÷ 100)). El conteo sale de la lista de cables: cables, puntas, mazos, submazos, puentes, elevaciones, longitud de ruta o cinchos aplicados. Una línea dada como porcentaje toma ese porcentaje de los minutos estándar de una etapa. Las líneas de cada etapa pertenecen a un área, según el método del tipo de producto: punto a punto arma en el área de panel, formboard arma primero el arnés en el área de formboard.

El ejemplo es la pequeña lista inventada que trae la aplicación, con los ajustes por defecto y 15 % de tolerancia. Todos los ejemplos de esta guía usan el año del plan 2027 (46 horas por persona a la semana): escriba 2027 en el campo Año del plan para seguirlos, porque si lo deja en blanco toma el año en curso.

```example
Lista de cables: ejemplo
Método: formboard
Demanda: 4
Año del plan: 2027
Personas por área: 1
Elevaciones estimadas: 2
Esperado minutos por unidad: 224.9944
Esperado minutos de ingeniería: 88.6305
Esperado minutos del área de formboard: 78.705
Esperado minutos del área de panel: 57.6591
```

## La cuadrilla y las unidades del trabajo

Los minutos de la tabla están pensados para una cuadrilla que todavía aprende el trabajo. Si la cuadrilla tiene experiencia, elija Con experiencia: los pasos de manejo por cable (kit y corte, recorte, ajuste y engarce, amarre y prueba de continuidad en formboard; cableado, recorte, ajuste y engarce y prueba de continuidad en punto a punto) toman (minutos de la tabla) × ((ritmo de la cuadrilla con experiencia) ÷ 100), 33 % por defecto. Las demás líneas por conteo conservan sus minutos, las de porcentaje como la inspección siguen a su base, y la tolerancia, la eficiencia meta y el arranque se aplican una sola vez cada uno.

La ingeniería se hace una vez por trabajo: sus líneas muestran (minutos del trabajo) ÷ (unidades en este trabajo), marcadas "una vez por trabajo", y el cálculo muestra los minutos de todo el trabajo. Con una unidad, esa unidad lleva todo.

```example
Lista de cables: ejemplo
Método: formboard
Demanda: 4
Año del plan: 2027
Personas por área: 1
Elevaciones estimadas: 2
Cuadrilla: con experiencia
Unidades en este trabajo: 4
Esperado minutos por unidad: 133.3091
Esperado minutos de ingeniería: 22.1576
Esperado minutos del área de formboard: 54.9195
```

## Capacidad y el área que limita

Las horas por unidad de un área son ((minutos) ÷ 60) ÷ ((eficiencia meta) ÷ 100); Ingeniería trabaja a eficiencia completa. Las unidades por semana son ((personas) × (horas por persona a la semana)) ÷ (horas por unidad), y el área con menos es el límite. Las personas necesarias son ((demanda) × (horas por unidad)) ÷ (horas por persona a la semana), redondeadas hacia arriba a la décima. Las horas por persona a la semana toman por defecto el máximo legal de México para el año del plan (48 en 2026, bajando 2 cada año hasta 40 en 2030).

```example
Lista de cables: ejemplo
Método: formboard
Demanda: 4
Año del plan: 2027
Personas por área: 1
Elevaciones estimadas: 2
Esperado unidades por semana del área de formboard: 29.81
Esperado unidades por semana en el límite: 29.81
Esperado personas necesarias en el área de formboard: 0.2
```

Con punto a punto la misma lista se arma en el área de panel, e Ingeniería pasa a ser el límite:

```example
Lista de cables: ejemplo
Método: punto a punto
Demanda: 4
Año del plan: 2027
Personas por área: 1
Elevaciones estimadas: 2
Esperado minutos por unidad: 431.4823
Esperado unidades por semana en el límite: 11.43
Esperado unidades por semana del área de panel: 12.35
```

## Arranque

Para un producto nuevo, cada área menos Ingeniería sube hasta la eficiencia meta durante las semanas de arranque, con una curva lineal, de inicio lento o de inicio rápido; sin arranque, trabaja a la meta desde la primera semana. Cada semana, las horas por unidad de un área son (horas estándar) ÷ ((eficiencia de esa semana) ÷ 100), y de ahí salen sus unidades por semana y sus personas necesarias. **Arranque** muestra la eficiencia de cada semana y las unidades por semana de cada área. Ingeniería no tiene arranque.

## Material

El cable por calibre es (longitud de ruta) × (1 + ((desperdicio de cable) ÷ 100)). Las terminales por código son (puntas que las usan) + (repuesto por tipo). Los cinchos aplicados son, por cada submazo, ((ruta más larga en pies) × 12) ÷ (separación entre cinchos en pulgadas), redondeado hacia arriba; cada tamaño toma ((cinchos aplicados) × (1 + ((desperdicio de cinchos) ÷ 100))) × ((reparto del tamaño) ÷ 100), redondeado hacia arriba a piezas enteras.

```example
Lista de cables: ejemplo
Método: formboard
Demanda: 4
Año del plan: 2027
Personas por área: 1
Elevaciones estimadas: 2
Esperado cable por unidad: 25.85 ft
Esperado terminales por unidad: 14
Esperado cinchos por unidad: 69
```

## El cálculo detrás de cada número

**Ver el cálculo** abre cada fórmula con cada valor nombrado y cada grupo entre paréntesis, y luego la misma fórmula con los números de esta corrida. Las fórmulas largas se dividen en pasos con nombre. Una línea encima dice: "Los nombres entre paréntesis son entradas o resultados anteriores. Resuelva primero los paréntesis más internos. "Redondear hacia arriba a la décima" significa la siguiente décima." El cálculo, las tablas y las exportaciones llevan el valor completo y redondean solo al mostrar, así que coinciden hasta el último dígito que se ve.

El cálculo y las cinco tablas completas bajo la respuesta empiezan plegados, para que la respuesta vaya primero: el cálculo se abre con **Ver cómo se calculó** o **Ver el cálculo** y se cierra con **Ocultar cómo se calculó**; cada tabla se abre con **Mostrar** y se cierra con **Ocultar**. En **Calcular** un pliegue se queda como usted lo dejó mientras cambian los datos; cada resultado guardado abre plegado.

## El detalle bajo la respuesta

Bajo la respuesta van, en este orden: **Con valores por defecto**, las entradas que tomaron un valor por defecto; el cálculo; **Advertencias**; las cinco tablas, **Capacidad por área** (con el tipo de producto, el método y las reglas), **Arranque**, **Material por unidad**, **Líneas de trabajo** (con la tolerancia en cada línea) y **Conteos de la lista de cables**; y luego **Ajustes distintos de los valores por defecto**, marcados "solo esta corrida" o "propio de la muestra, solo esta corrida" donde aplica. Los valores por defecto tomados, cada advertencia y los ajustes distintos siempre se muestran.

La columna Fuente de cada tabla dice de dónde salió una cifra: contado, tabla, por defecto, derivado, capturado, estimado y otras. Una línea que se hace una vez por trabajo dice "(una vez por trabajo)"; una al ritmo de la cuadrilla con experiencia, "(cuadrilla con experiencia, 33 %)".

## Advertencias

Las advertencias nombran la fila de la lista de la que vienen: sin grupo (se agrupa por sus dispositivos), sin longitud de ruta (cuenta como 0 ft), un calibre que no está en el catálogo de cables, un código de terminal que no está en la tabla de terminales; y, para toda la corrida, sin fuente de elevaciones, corte automático en formboard (su línea de kit y corte sigue manual) o estimaciones de fábrica en uso. Las filas vacías de la plantilla aparecen como ignoradas. Con el interruptor de reglas anteriores encendido, **Dónde difieren las reglas anteriores** lista cada diferencia.

## Resultados guardados

**Guardar** conserva la corrida con quién la hizo, cuándo, la versión de ajustes y cualquier cambio de una sola corrida; una corrida guardada nunca cambia. **Resultados guardados** las lista de la más nueva a la más vieja, las últimas 500: el número, **Nombre**, **Tipo de producto**, **Área que limita**, **Horas por unidad**, **Por** y **Cuándo**; en un teléfono, el número, el nombre, el área que limita y **Abrir**. En modo individual una corrida dice "calculado en esta computadora". Si aún no hay ninguna, la lista lo dice.

**Abrir** muestra un resultado como lo muestra **Calcular**, con sus exportaciones, el panel **Áreas** y el detalle, bajo una línea que nombra el resultado, su versión de ajustes, quién lo guardó y cuándo. Se lee en el idioma y las unidades actuales de la página. Todos los roles pueden abrir y exportar resultados guardados.

## Exportaciones

Después de **Guardar**, y en un resultado guardado abierto, **Exportar el resultado N** queda justo bajo la respuesta: **Informe PDF**, **Libro XLSX**, cuyo cálculo son fórmulas vivas sobre celdas con nombre, así que un valor cambiado en su hoja Entradas se sigue en todo, **CSV**, y **Archivo de entrega**, el JSON para un plan de capacidad, que nunca lleva tarifas ni costos.

El PDF, el XLSX y el CSV salen en el idioma de la página y nombran lo que nombra la pantalla, con sus palabras y sus formatos de número; el archivo de entrega se queda en inglés, para los programas que lo leen. Las longitudes siguen el interruptor **ft / m**. Cada archivo se llama "resultado" (el de entrega, "result"), el número del resultado y su nombre. Las horas se imprimen en su reloj, con la zona. Las tarifas y los costos solo salen en los informes de un Usuario avanzado o un Administrador. Si una exportación falla, una nota dice por qué.

## Lo que llevan los informes

El PDF, el XLSX y el CSV siguen el orden en que planea un área de arneses: capacidad, material, mano de obra y, al final, costo. Donde un informe muestra partes junto a un total, como la mano de obra y el material junto al costo por unidad, las partes se redondean para que sumen el total tal como se muestra, así que una parte puede diferir una centésima de su propio redondeo.

## Ajustes y quién puede cambiarlos

**Ajustes** nombra la versión de ajustes en uso, cuándo se guardó y quién, y luego cada valor que usa la calculadora, un panel por ajuste: su nombre, su unidad, una etiqueta de dónde salió el valor (por defecto, capturado, medido, tabla y otras), una etiqueta **estimado** para una estimación de fábrica, el valor y su nota. **Versiones de ajustes**, al final, lista cada versión. Los Lectores y Creadores ven los ajustes solo para leer, sin las tarifas de mano de obra ni los precios, con las notas de fábrica y sin las notas de las versiones.

## Lo que guardan los ajustes

Los ajustes son: los tipos de producto; el método por tipo de producto y el área por línea; las tablas de métodos; los minutos de los métodos de etiquetado y de corte; la ingeniería por pie de cable; el ritmo de la cuadrilla con experiencia y los pasos que acelera; la tolerancia; las horas por persona a la semana y el máximo legal de México por año; la eficiencia meta; las semanas y la curva de arranque; el desperdicio de cable; las elevaciones de la distribución de montaje; la separación de cinchos, su desperdicio y su reparto por tamaño; las terminales de repuesto; la declaración de importación y exportación, que enciende el paso de declaración del método punto a punto; los valores por defecto para una corrida; el interruptor de reglas anteriores, que reproduce las reglas de hojas anteriores solo para comprobarlas; la tabla de terminales, el catálogo de cables, las partes de cinchos y los consumibles; y la tarifa de mano de obra por área.

## Iniciar sesión

En modo de equipo la aplicación abre en **Iniciar sesión**: escriba el **Usuario** y la **Contraseña** que le dio su Administrador. Si no son correctos dice "El usuario o la contraseña no son correctos." Tras cinco intentos fallidos en 15 minutos, ese usuario tiene que esperar ("Demasiados intentos. Espere 15 minutos y vuelva a intentarlo."). Una cuenta inactiva no puede iniciar sesión. **Cerrar sesión**, junto a las pestañas, termina su sesión; un cambio de su rol o contraseña por un Administrador, o una desactivación, también la termina.

## Cuentas

Solo un Administrador ve **Cuentas**. La aplicación funciona en uno de dos modos. Individual, el modo por defecto, no pide inicio de sesión: la única persona que la usa es Administrador. **Cambiar a modo de equipo** pide el usuario del primer Administrador y una contraseña de 8 caracteres o más, e inicia la sesión de ese Administrador; si la aplicación ya funcionó en modo de equipo y aún tiene un Administrador activo, los dos cuadros no se usan y la página pasa directo a **Iniciar sesión**. **Cambiar a modo individual** regresa. El modo de equipo pide inicio de sesión y tiene cuatro roles: Lector ve resultados guardados, Creador además calcula y guarda, Usuario avanzado además cambia ajustes, tarifas y costos, y Administrador además administra las cuentas.

## Administrar las cuentas

En modo de equipo cada cuenta muestra su rol, que puede cambiar ahí mismo, **Activa** o **Inactiva** con **Desactivar** o **Activar**, y un cuadro para una nueva contraseña con **Fijar contraseña**, que espera 8 caracteres o más. **Agregar cuenta** pide un usuario (letras, dígitos, punto, guion o guion bajo, 64 como máximo; uno ya tomado se rechaza), una contraseña de 8 o más y un rol, que empieza en Creador. El modo de equipo conserva al menos un Administrador activo: al último no se le puede desactivar ni dar otro rol.

## Para Usuario avanzado y Administrador

Esta parte de la guía solo la ven los Usuarios avanzados y los Administradores. Los demás usuarios calculan con los valores por defecto que usted fija. En **Ajustes**, **Editar** abre un ajuste: su **Valor**, escrito en la forma en que se muestra, **Nota sobre este ajuste** y **Qué cambió y por qué**. **Guardar como nueva versión** crea una versión de ajustes con su nombre, la hora y su nota; **Cancelar** lo deja como estaba. Un valor que no se puede leer, o que cambia la forma del ajuste, se rechaza y no se guarda nada.

Una corrida se detiene hasta que el tipo de producto tenga método, punto a punto o formboard: cuando se detiene en **Calcular**, **Arnés en formboard** o **Cableado punto a punto** lo elige ahí mismo, y eso guarda una versión de ajustes; en **Esta semana**, **Abrir el planeador completo** lleva el trabajo ahí para elegirlo.

## Cambios solo para esta corrida

Para probar un valor en una sola corrida, use **Cambios solo para esta corrida** en **Calcular**: **Agregar un cambio**, elija el **Ajuste** por su nombre (cualquier ajuste menos **Valores por defecto para una corrida**, que solo llena campos en blanco) y escriba su **Valor para esta corrida** en la forma que se muestra (uno que no se puede leer detiene la respuesta y se nombra); la cruz a su lado lo quita. El resultado lo marca "solo esta corrida", y los ajustes guardados no cambian.

## La demostración pública

En la demostración pública, una línea sobre cada pantalla dice "Demostración pública: no se guarda nada. Calcule y exporte cuantas veces quiera.", y una segunda línea corta debajo dice "Lo que escriba se envía al servidor de esta demostración; otros visitantes no lo ven." No hay inicio de sesión ni **Cuentas**: cada navegador es su propio visitante, un Usuario avanzado, así que se ven las tarifas, los costos y todos los ajustes. Ahí los **Ajustes** no se guardan; cambie un valor en **Cambios solo para esta corrida**, y un método elegido cuando una corrida se detiene es un cambio solo para esa corrida. Lo que escribe va al servidor de la demostración y no se muestra a otros visitantes; el servidor gratuito de la demostración pierde su disco al dormirse, reiniciarse o volver a desplegarse, así que sus corridas se conservan solo hasta entonces. Su navegador se distingue de los demás por una cookie, así que los **Resultados guardados** en la demostración necesitan las cookies activadas: un navegador que las rechaza es un visitante nuevo en cada solicitud y no vuelve a encontrar sus corridas guardadas. Sus informes dicen "calculado en la demostración pública".

## Tarifas y costos

Las tarifas por área y los precios de material solo los ve usted, como la sección de costo: una columna **Costo** en **Capacidad por área**, **Tarifa por hora** y **Costo** en **Líneas de trabajo**, **Precio por unidad** y **Costo** en **Material por unidad**, **Costo** en **Una unidad lleva**, y el costo en sus informes. El costo de mano de obra por área es ((minutos) ÷ 60) × (tarifa por hora); el costo de material es (cantidad) × (precio por unidad). Las tarifas y precios de fábrica son valores planos de ejemplo: reemplácelos con los suyos.

```example
Lista de cables: ejemplo
Método: formboard
Demanda: 4
Año del plan: 2027
Personas por área: 1
Elevaciones estimadas: 2
Esperado costo de mano de obra por unidad: 45.00
Esperado costo de material por unidad: 22.99
Esperado costo por unidad: 67.98
```

El gabinete de muestra, con los ajustes por defecto, toma un poco menos de 17 minutos por cable. Si usted midió su propio trabajo, ajuste las tablas de métodos a sus tiempos.

```example
Lista de cables: muestra
Método: formboard
Demanda: 2
Año del plan: 2027
Personas por área: 1
Esperado minutos por unidad: 8,460.6
Esperado personas necesarias en el área de formboard: 4.3
```
