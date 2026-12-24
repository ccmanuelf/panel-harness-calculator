# Guía de uso

Esta calculadora convierte la lista de cables de un tablero de control en minutos de trabajo por unidad, las unidades por semana que cada área puede hacer, las personas que pide una demanda y el cable, las terminales y los cinchos por unidad. Busca una estimación muy buena y realista a partir de buenos valores por defecto, no una cifra exacta, y cada número muestra de dónde viene.

La calculadora se basa en métodos publicados, y sus resultados se han comparado con un estudio publicado. Cada valor por defecto es un punto de partida: un Usuario avanzado o un Administrador puede cambiar cualquiera para que se ajuste a su taller.

## Esta semana

La aplicación abre en **Esta semana**, para cada rol, y pregunta: "¿Puede mi cuadrilla armar N unidades esta semana?" Pide la lista de cables, las unidades de esta semana y las personas en cada área del taller (formboard y panel, o solo panel); Ingeniería se queda con su ajuste. Lo demás sale de los ajustes actuales, como un campo en blanco en **Calcular**, el planeador completo, y da las mismas cifras.

Primero sale la muestra (1 unidad, 3 personas) en punto a punto, su propio método, hasta que algo cambie; un trabajo suyo usa el método configurado, como este ejemplo en formboard.

La respuesta son las unidades por semana en el área que limita, y lo que sobra o falta: (unidades por semana en el límite) − (demanda). **Ver cómo se calcula** muestra cada paso; **Abrir el planeador completo** lleva este trabajo. La pantalla usa el año en curso; este ejemplo, 2027.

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

## Calcular una lista de cables

Abra **Calcular**. La primera vez muestra una muestra: un gabinete de control de 500 cables con la forma del gabinete promedio de un estudio publicado, con la guía paso a paso activa. Pulse **Empezar la mía** para limpiarla, o **Cargar la muestra** para verla de nuevo.

Solo se necesita la lista de cables, marcada con una estrella: péguela, o elija un archivo CSV o XLSX. Cada campo muestra su valor por defecto en gris, y un campo en blanco lo toma: el tipo de producto, la demanda en unidades por semana, el año del plan, las personas en cada área, las elevaciones y puentes estimados, y los métodos de etiquetado y corte. La respuesta, las unidades por semana en el área que limita, se actualiza mientras escribe. Nada se guarda hasta que pulse **Guardar**.

Bajo la respuesta, el resultado lista las entradas que tomaron un valor por defecto, luego el cálculo, las áreas, cada línea de trabajo, el material y el arranque. Las advertencias nombran la fila de la lista de la que vienen; las filas vacías de la plantilla aparecen como ignoradas.

## La lista de cables

Una fila por cable, o por grupo de cables iguales con una cantidad: dispositivo, punto y tipo de terminal de origen; dispositivo, punto y tipo de terminal de destino; calibre, color, cantidad, longitud de ruta dentro y fuera del tablero, grupo y, si quiere, un submazo y un nivel. Una fila a JUMPER es un puente, una a GND una tierra. Las longitudes siguen el cambio **ft / m** de arriba; el cálculo corre en pies, porque los estándares de tiempo son por pie.

## Cómo se calculan los minutos

Cada línea de trabajo es (conteo) × (minutos por ocurrencia) × (1 + (tolerancia ÷ 100)). El conteo sale de la lista de cables: cables, puntas, mazos, submazos, puentes, elevaciones, longitud de ruta o cinchos aplicados. Una línea dada como porcentaje toma ese porcentaje de los minutos estándar de una etapa. Las líneas de cada etapa pertenecen a un área, según el método del tipo de producto: punto a punto arma en el área de panel, formboard arma primero el arnés en el área de formboard.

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

Los minutos de la tabla están pensados para una cuadrilla que todavía aprende el trabajo. Si la cuadrilla tiene experiencia, elija Con experiencia: los pasos de manejo por cable (kit y corte, recorte, ajuste y engarce, amarre y prueba de continuidad en formboard; recorte, ajuste y engarce y prueba de continuidad en punto a punto) toman (minutos de la tabla) × (ritmo de la cuadrilla con experiencia ÷ 100), 33 % por defecto. Las demás líneas por conteo conservan sus minutos, las de porcentaje como la inspección siguen a su base, y la tolerancia, la eficiencia meta y el arranque se aplican una sola vez cada uno.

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

Las horas por unidad de un área son (minutos ÷ 60) ÷ (eficiencia meta ÷ 100); Ingeniería trabaja a eficiencia completa. Las unidades por semana son ((personas) × (horas por persona a la semana)) ÷ (horas por unidad), y el área con menos es el límite. Las personas necesarias son ((demanda) × (horas por unidad)) ÷ (horas por persona a la semana), redondeadas hacia arriba a la décima. Las horas por persona a la semana toman por defecto el máximo legal de México para el año del plan (48 en 2026, bajando 2 cada año hasta 40 en 2030).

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

Para un producto nuevo, la eficiencia del área que limita sube hasta la meta durante las semanas de arranque, con una curva lineal, lenta o rápida. Las horas por unidad de cada semana son las horas estándar ÷ (la eficiencia de esa semana ÷ 100), y de ahí salen sus unidades por semana y sus personas necesarias. Ingeniería no tiene arranque.

## Material

El cable por calibre es (longitud de ruta) × (1 + (desperdicio de cable ÷ 100)). Las terminales por código son las puntas que las usan más las de repuesto por tipo. Los cinchos siguen la separación entre cinchos a lo largo de la ruta más larga de cada submazo, más el desperdicio de cinchos, repartidos por tamaño y redondeados hacia arriba a piezas enteras.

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

**Ver el cálculo** abre cada fórmula con cada valor nombrado y cada grupo entre paréntesis, y luego la misma fórmula con los números de esta corrida. Las fórmulas largas se dividen en pasos con nombre. El cálculo, las tablas y las exportaciones llevan el valor completo y redondean solo al mostrar, así que coinciden hasta el último dígito que se ve.

El cálculo y las cinco tablas completas bajo la respuesta (capacidad por área, el arranque, material por unidad, líneas de trabajo y conteos de la lista de cables) empiezan plegados, para que la respuesta vaya primero: el cálculo se abre con **Ver cómo se calculó** o **Ver el cálculo**, cada tabla con **Mostrar**, y cada uno se cierra con **Ocultar**. Las entradas que tomaron un valor por defecto, cada advertencia y lo que esta corrida cambió siempre se muestran.

## Resultados guardados y exportaciones

**Guardar** conserva la corrida con quién la hizo, cuándo, la versión de ajustes y cualquier cambio de una sola corrida; una corrida guardada nunca cambia. Ábrala en **Resultados guardados**. Expórtela como informe PDF, como libro XLSX cuyo cálculo son fórmulas vivas sobre celdas con nombre, como CSV, o como el archivo JSON de entrega para un plan de capacidad, que nunca lleva tarifas ni costos. Cada informe nombra lo que nombra la pantalla, con sus palabras. Las horas se imprimen en su reloj, con la zona.

En **Calcular** puede nombrar el tablero o producto para el que son los números, con una descripción corta, una línea cada uno. La respuesta y cada informe lo nombran, o dicen que la corrida no nombra ninguno; nunca cambia un número. El PDF, el XLSX y el CSV siguen el orden en que planea un área de arneses: capacidad, material, mano de obra y, al final, costo. Donde un informe muestra partes junto a un total, como la mano de obra y el material junto al costo por unidad, las partes se redondean para que sumen el total tal como se muestra, así que una parte puede diferir una centésima de su propio redondeo.

## Ajustes y quién puede cambiarlos

**Ajustes** guarda cada valor que usa la calculadora: los métodos por tipo de producto, las tablas de métodos, los minutos de etiquetado y corte, la tolerancia, la eficiencia meta, el arranque, las horas por persona a la semana, el desperdicio de cable y de cinchos, la separación y el reparto de cinchos, las terminales de repuesto, la tabla de terminales y los consumibles. Los Lectores y Creadores ven los ajustes sin tarifas ni precios, solo para leer.

## Cuentas

La aplicación funciona en uno de dos modos. Individual, el modo por defecto, no pide inicio de sesión: la única persona que la usa es Administrador. El modo de equipo pide inicio de sesión y tiene cuatro roles: Lector ve resultados, Creador además calcula y guarda, Usuario avanzado además cambia ajustes, tarifas y costos, y Administrador además administra cuentas. El último Administrador activo no se puede quitar.

## Para Usuario avanzado y Administrador

Esta parte de la guía solo la ven Usuario avanzado y Administrador. Los demás usuarios calculan con los valores por defecto que usted fija. En **Ajustes** usted cambia cualquier valor; cada guardado crea una versión de ajustes con su nombre, la hora y una nota breve. Una corrida se detiene hasta que el tipo de producto tenga método, punto a punto o formboard: cuando se detiene, puede elegir el método ahí mismo, y eso guarda una versión de ajustes. Para probar un valor en una sola corrida, use **Cambios solo para esta corrida**: el resultado lo marca y los ajustes guardados no cambian.

Las tarifas por área y los precios de material solo los ve usted, como la sección de costo. El costo de mano de obra por área es (minutos ÷ 60) × (tarifa por hora); el costo de material es (cantidad) × (precio por unidad). Las tarifas y precios de fábrica son valores planos de ejemplo: reemplácelos con los suyos.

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
Esperado minutos por unidad: 8460.6
Esperado personas necesarias en el área de formboard: 4.3
```
