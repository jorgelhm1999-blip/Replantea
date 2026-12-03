# Peka

Aplicación local de replanteo de ejes en DWG/DXF para Windows de 64 bits.

## Descargar el programa

1. Abra **Actions → Compilar Peka para Windows**.
2. Entre en la última ejecución terminada correctamente.
3. En **Artifacts**, descargue **Peka-Windows-x64**.
4. Descomprima el ZIP y abra **Peka.exe**.

El ejecutable lleva Python y sus dependencias integrados. El usuario final no necesita instalar Python ni ejecutar los `.cmd` del prototipo anterior.

## Compilación automática

El workflow usa Windows 2022 y Python 3.12 x64. Ejecuta pruebas geométricas, comprueba lectura DXF/DWG y arranque de la interfaz, compila con PyInstaller y ejecuta las mismas comprobaciones desde el binario congelado. Solo publica el artefacto de descarga si las comprobaciones terminan correctamente.

Se activa al actualizar el código en `main` o manualmente con **Run workflow**. No requiere tokens ni secretos adicionales. Los artefactos duran 30 días; puede regenerarlos ejecutando de nuevo el workflow.

## Uso

Seleccione una fila para resaltar el eje en el mapa. Ordene los ejes con **Mayús + ↑ / ↓** o los botones Subir/Bajar, o arrastre filas hasta la línea naranja de inserción. La flecha del eje resaltado muestra el sentido creciente. La numeración sigue el orden de las filas y el sentido del eje, para sus extremos y los PI de las curvas. Los puntos compartidos conservan su primer número. Cambiar el orden reinicia las posiciones de etiquetas recolocadas.

La escala se mantiene internamente; por defecto se aplica **1:2000** y no se muestra selector. Los perfiles fijan alturas y marcas de 3 m. Los PK se rotulan cada 100 m en ambas escalas y todos los textos generados usan ARIAL; consulte `LEEME_USO.txt`. Los radios se exportan como DIMENSION radiales editables. Los rótulos de centro quedan próximos al centro, sin directriz. En cada cambio recta/curva se dibuja una marca perpendicular con RECTA y R=XXX.XXX a ambos lados, alineados con ella, y el PK exacto en el extremo. Los brazos predeterminados son 3,5 m y 32,646 m, sin controles editables en la interfaz. Las anotaciones usan ACI 9 y RGB 192,192,192; los vértices usan ARIAL y RGB 0,0,250.

Configure nombre y PK inicial, revise el sentido y calcule. Puede mover etiquetas y exportar un DXF nuevo con puntos, tangencias, centros, radios, PK y cuadros X/Y. Incluye CSV de coordenadas, curvas y elementos e informe de incidencias. Las tablas son entidades LINE/TEXT editables.

**Glorietas (0.4.0):** seleccione uno o varios ejes y pulse **Marcar glorieta** o **Quitar glorieta**. También puede alternar la columna **Glorieta** con doble clic. La clasificación es manual; puede aplicarse a varios arcos independientes de una misma glorieta. Recalcula sin cambiar el encuadre. Los ejes marcados no generan V (incluidos PI y encuentros), ni líneas auxiliares hacia la intersección de tangentes; conservan centros, tangencias, radios y PK. Un acceso sin marcar genera V en sus extremos y en los PI de sus curvas. `Ejes.json` documenta la clasificación; no es un archivo de sesión reimportable.

**Tablas:** ARIAL de altura 2; columnas de 10 / 19,2289 / 19,2289 y todas las filas de altura 4, en unidades de modelo, para ambas escalas. X/Y tienen justificación medio centro y su punto de alineación queda 9,1366 a la derecha y 2,0211 abajo desde la esquina superior izquierda de cada celda de datos. Identificadores V/C/TE/TS azules (RGB 0,0,255); coordenadas, cabeceras, títulos subrayados y rejilla negros (RGB 0,0,0). Cabecera escalonada con X/Y, sin celda vacía sobre el identificador. Vértices a la izquierda, centros a la derecha y tangentes debajo de centros. No se inventan bases BR ni cotas Z.

**Anotaciones de curvas (0.5.0):** cada centro tiene círculo de radio 1 y MTEXT ARIAL de altura 1,75, ambos azules RGB 0,0,250. El MTEXT tiene fondo RGB 250,250,250, factor de borde 1,0001 y no lleva directriz. Además del radio, las curvas con PI finito y sin marcar como glorieta llevan una DIMENSION del ángulo interior entre PI–TE y PI–TS, en grados centesimales con cuatro decimales: flechas oblicuo grueso ARCHTICK de 0,75, extensión 1,25 y desfase 0,625. Las dos tangentes se rotulan con MULTILEADER nativas `TE=…` y `TS=…` (longitud de cada segmento, dos decimales) apuntando a sus puntos medios: recta, sin extremo de cota, conexión horizontal y separación de 0,5, extensión de directriz activada, ARIAL 1,5, enlaces izquierdo/derecho «subrayar línea superior» y sin marco. Ángulo y directrices negros. La colocación se calcula automáticamente y es editable en CAD. El DXF de salida es al menos 2013 para conservar la propiedad de extensión de directriz; el archivo de entrada conserva su versión y geometría. Las glorietas mantienen centros y radios, sin ángulos ni directrices hacia PI.

El archivo original conserva su geometría. No se ajustan radios ni se cierran ejes automáticamente; los arcos compatibles se agrupan solo para replanteo. La numeración es provisional hasta revisarla. El cálculo es en XY; no se generan cotas Z ni bases topográficas no aportadas. Consulte `LEEME_USO.txt` para formatos admitidos y limitaciones.

## Desarrollo y pruebas

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-build.txt
.venv\Scripts\python -m unittest discover -s . -p "test_*.py" -v
.venv\Scripts\python launcher.py --self-test --gui-test --report source-selftest.json
.venv\Scripts\python -m PyInstaller --noconfirm --clean Peka.spec
```

El repositorio contiene exclusivamente código y un DWG sintético de prueba. No contiene planos reales ni coordenadas de proyectos.

## Interfaz e inicio (0.6.0)

Introducción aprobada de 12,5 segundos al iniciar, con Abrir ahora o Escape para acceder directamente. Interfaz con cabecera azul marino, acciones en azul petróleo y filas alternas. Se retira la línea informativa de alturas; las incidencias se conservan en un panel oculto que se abre con Mostrar incidencias. Icono propio de eje bajo una lupa en el ejecutable Windows, título, barra de tareas y cabecera superior derecha.

## Formato por capas (0.7.0)

Las anotaciones generadas se exportan Por capa, sin colores verdaderos fijados en las entidades. Auxiliares, radios, ángulos, marcas y textos de PK, nombres de ejes y transiciones negros. Identificadores V/TE/TS/C azules; tablas con rejilla y coordenadas negras e identificadores azules. Capas de textos de puntos: RP_VERTICES_TXT, RP_TANGENCIAS_TXT y RP_CENTROS_TXT. TextoM ARIAL 1,75, anchura definida 1,75, espaciado exacto 2,9167 y fondo blanco con factor 1,0001. El radio lleva texto negro con esos mismos valores; los ángulos mantienen texto negro sobre fondo blanco.

RP_PK agrupa las marcas ordinarias y todos los rótulos de PK, incluidos los de tangencias. Los PK ordinarios siguen la perpendicular de su marca y se sitúan a su lado, alineados con ella. Las líneas de transición y sus textos RECTA/R conservan RP_TRANSICIONES.

Las distancias XY directas entre V consecutivos se rotulan en el orden de recorrido de cada eje, sin conectar listas de ejes distintos. TextoM V12-V11=XX.XX en 03_RVI_REP_DIST_VERTICES_TXT, RGB 0,187,250, ARIAL 1,5, espaciado exacto 2,5 y sin fondo. En glorietas no se inventan V ni distancias entre ellos.

## Vértices de replanteo (0.8.1)

Se numeran V el inicio y el final de cada eje y los PI de sus curvas (intersecciones de sus tangentes). Las tangencias intermedias TE/TS, los quiebros interiores entre rectas y los cruces entre ejes no generan V por sí solos. Si un extremo del eje coincide con TE/TS, conserva ambas identificaciones: es V por ser extremo. Los extremos coincidentes comparten un único número V; en un eje cerrado, inicio y final comparten V y conservan ambos PK. Las glorietas marcadas siguen sin generar V. La numeración, las tablas, los CSV y las distancias entre V aplican este criterio.

## Guardar progreso y añadir ejes (0.9.0)

**Guardar proyecto** (Ctrl+S) crea un único archivo `.peka.json` con la geometría CAD y el estado de trabajo. **Guardar como…** permite una copia con otro nombre. **Abrir proyecto** (Ctrl+O) recupera el orden de ejes, nombres, sentido, PK, activación, glorietas, escala, brazos de transición, centros visibles, encuadre y posiciones manuales de etiquetas. El proyecto no depende de la ubicación ni de la existencia del DWG/DXF original y se puede abrir en versiones posteriores compatibles con su esquema. Antes de cerrar o sustituir un trabajo con cambios se ofrece Guardar / Descartar / Cancelar. El guardado es atómico para conservar el archivo anterior si se produce un error.

**Añadir ejes desde DWG / DXF** (Ctrl+I) permite seleccionar los ejes de otro dibujo, con lista y vista previa. Se añaden al final sin sustituir el dibujo actual ni cambiar la configuración de los ejes anteriores. Se identifican geometrías ya cargadas (también recorridas en sentido inverso) y se evitan duplicados; la comparación exige la misma segmentación y geometría, redondeadas a 6 decimales en XY y 12 en bulge. Los identificadores CAD y nombres nuevos se resuelven sin colisiones. Solo se importan las entidades seleccionadas. No se aplica desplazamiento, reproyección ni escala; las coordenadas deben pertenecer al mismo sistema. Si ambos dibujos declaran unidades diferentes, se bloquea la incorporación.

Flujo habitual: ordenar una vez los ejes → Guardar proyecto → al cambiar de versión abrir el proyecto → Añadir ejes si faltan → guardar. Añadir geometría modificada no reemplaza automáticamente los ejes antiguos: seleccione únicamente los ejes que quiera incorporar. `Ejes.json` y `Configuracion.json` siguen siendo informes de exportación; el archivo para reanudar el trabajo es el guardado con **Guardar proyecto**.

## Autoría y compilación (0.9.1)
Eje y pulso rojos; ©JHM pequeño solo en la esquina inferior derecha de la animación. Autor interno: Jorge Huerto Moreno. Motor, proyectos y formato CAD se compilan a extensiones nativas Cython. El empaquetado rechaza su bytecode. Dificulta la extracción, no impide toda ingeniería inversa. No incorpora firma digital ni cambia la visibilidad del repositorio.

## Curvas continuas y numeración común (0.9.3)
Los arcos consecutivos de un eje se unifican para cálculo si comparten centro, radio, giro y continuidad. También se unen ejes consecutivos compuestos únicamente por arcos de la misma circunferencia, con sentido compatible y PK inicial cero o continuo. El cálculo usa el nombre y PK del primero; los originales permanecen en el proyecto y en el CAD. No se agrupan glorietas marcadas, vueltas completas ni arcos de distinto centro o giro. La curva completa genera un único PI, TE, TS y C. Si es V45, los identificadores son TE45, TS45 y C45. Las curvas sin V (glorietas o PI no finito) reciben números disponibles sin colisionar con los V. Al abrir proyectos 0.9.0/0.9.1 con etiquetas movidas se retiran esas posiciones antiguas y se informa, pues la numeración puede cambiar; el resto del trabajo se conserva.

## Peka e interfaz simplificada (0.9.3)
Nombre actualizado a Peka (sin tilde), incluida la animación, las propiedades de Windows y Peka.exe. Se ocultan escala y brazos de transición; los valores predeterminados permanecen 1:2000, 3.5 m y 32.646 m. Los proyectos ya guardados conservan sus ajustes. Los nuevos proyectos se guardan como .peka.json y siguen abriéndose los antiguos .replantea.json. El repositorio conserva su ubicación.

## Cuadro Excel (0.9.4)
Cada exportación incluye Cuadro_de_ejes.xlsx: tablas por eje con título editable, Tipo, P.K., X, Y, azimut centesimal de entrada, radio con signo (positivo a derecha), parámetro cero para rectas/arcos, longitud y punto final. Arial 11 aproximado de la captura; colores #4F81BD y #B8CCE4. No se asigna un CRS desconocido. Los arcos ya unificados se exportan como un elemento. Los números usan formato Excel; los azimuts se muestran con punto y cuatro decimales como en la referencia.

## Animación sin marca de agua (0.9.5)
Se elimina ©JHM de la animación de inicio. Se conserva el resto del diseño y las funciones de Peka.

## Auditoría numérica (0.9.6)
Se unifica la presentación generada por Peka: punto de millares y coma decimal. DXF: coordenadas y radios con 3 decimales; tangentes y distancias con 2; ángulos centesimales con 4; PK conserva la notación 1+234,567. Las cotas siguen siendo DIMENSION con medida geométrica original y texto español explícito, también en sus bloques de representación. Los textos del dibujo de origen no se alteran.
Excel: azimuts convertidos a valores numéricos; formatos explícitos es-ES con agrupación y 2 decimales para PK/coordenadas/longitud, 3 para radio/parámetro y 4 para azimut. Excel puede aplicar los separadores personalizados del usuario si los ha configurado globalmente. Los puntos internos de los formatos OOXML y de las coordenadas DXF son sintaxis de archivo, no rótulos. CSV y JSON técnicos mantienen su sintaxis de intercambio.

## Glorietas: solo centro (0.9.7)
Una glorieta marcada solo genera un centro C y sus coordenadas. Arcos/ejes marcados con centro coincidente comparten C, incluso si tienen radios diferentes. Glorietas con centros distintos reciben C distintos. Se eliminan tangencias, vértices, PK, transiciones, cotas radiales/angulares, directrices y nombres sobre el trazado marcado. El CAD fuente se conserva. El Excel sustituye sus cuadros de alineaciones por cuadros Centro/X/Y; Coordenadas.csv y la tabla CAD contienen el mismo centro único. Curvas.csv y Elementos.csv no incluyen sus arcos. Ejes.json mantiene los ejes y su clasificación. Si los arcos de un mismo eje marcado no comparten centro se rechaza la clasificación con aviso, sin inventar un centro; los ejes marcados sin arcos no generan un centro y se informa.

Al reabrir proyectos anteriores con glorietas y etiquetas movidas se reinician esas posiciones con aviso, ya que las referencias de centro pueden cambiar. El orden, nombres, sentidos y configuración se conservan.

## Radio máximo de cota angular (0.9.8)
El radio gráfico de las cotas angulares de 3 puntos se limita a 25 m desde el PI. Se aplica min(25, radio calculado anteriormente), manteniendo el criterio anterior para cotas menores. No cambia el radio geométrico del eje, el ángulo medido, los puntos TE/TS ni la cota radial. Las glorietas mantienen su tratamiento de centro único, sin cotas angulares.
