---
layout: default
title: "Modelos de elevación"
parent: "Cartografía territorial"
grand_parent: "Geografía y paisaje"
nav_order: 2
has_children: false
permalink: /geografia/cartografia/modelos-de-elevacion/
editorial_status: developed
last_modified_at: 2026-12-15
description: "Modelos digitales de elevación de la Sierra de Francia: LiDAR, relieve, pendientes, perfiles, cuencas y visibilidad."
---

# Modelos de elevación de la Sierra de Francia

El relieve serrano condiciona la distribución de los bosques, las comunicaciones, la circulación del agua y la organización de los asentamientos. Los modelos digitales de elevación permiten estudiar estas relaciones mediante datos espaciales que representan las alturas del territorio.

Su utilidad supera la elaboración de imágenes tridimensionales. Permiten medir pendientes, construir perfiles, estimar divisorias y analizar las relaciones visuales entre diferentes lugares. Para obtener resultados fiables es necesario comprender cómo se construyen estos modelos y cuáles son sus limitaciones.

## Representar digitalmente el relieve

Un modelo de elevaciones describe la distribución espacial de las alturas. Una forma habitual de representación utiliza una cuadrícula regular en la que cada celda contiene un valor de elevación.

La dimensión horizontal de la celda determina la resolución espacial nominal del producto. Una cuadrícula de cinco metros representa el terreno mediante celdas de cinco metros de lado, pero esto no significa que sus alturas tengan una exactitud vertical de cinco metros.

Los valores pueden proceder de levantamientos topográficos, técnicas fotogramétricas, sensores láser u otras fuentes. La interpolación utilizada para construir una superficie continua influye en la representación de formas pequeñas y discontinuidades.

En un territorio montañoso, la elección del modelo puede afectar a los resultados obtenidos en collados estrechos, gargantas, crestas y laderas abruptas. El Atlas debe conservar información sobre el producto empleado en cada investigación.

## Terreno, superficies y vegetación

Conviene distinguir el modelo digital del terreno, que intenta representar la superficie del suelo, del modelo digital de superficies, que puede incluir las alturas de edificios, árboles y otros elementos situados sobre ella.

Esta diferencia tiene consecuencias prácticas. Para estudiar una divisoria natural interesa generalmente la geometría del terreno. Para analizar la visibilidad desde un camino puede ser necesario considerar también la vegetación y las construcciones.

La diferencia entre dos modelos compatibles puede utilizarse para estimar la altura de elementos situados sobre el suelo. No obstante, la comparación requiere comprobar su alineación, fecha, resolución y referencia vertical.

| Producto | Aplicación orientativa |
|---|---|
| Modelo digital del terreno | Relieve, pendientes y drenaje |
| Modelo digital de superficies | Obstáculos y configuración superficial |
| Nube de puntos clasificada | Análisis detallado de terreno y estructuras |
| Modelo de altura normalizada | Estimación de alturas sobre el terreno |

Una diferencia entre superficies no constituye automáticamente una medición dendrométrica fiable. Las copas de los árboles, los bordes de edificios y las zonas de vegetación densa requieren especial atención.

## LiDAR y levantamientos aerotransportados

La tecnología LiDAR utiliza pulsos láser para obtener información sobre la posición de superficies y objetos. En los levantamientos aerotransportados, la combinación de las mediciones del sensor con datos de posicionamiento y orientación permite construir nubes de puntos tridimensionales.

Parte de los pulsos puede alcanzar el suelo a través de huecos de la vegetación. Los procedimientos de clasificación intentan distinguir los puntos correspondientes al terreno de aquellos asociados a árboles, edificios u otros elementos.

La densidad de puntos y la calidad de la clasificación condicionan la capacidad de representar detalles. Un bosque cerrado puede dificultar la obtención de observaciones directas del suelo, especialmente cuando existen varios estratos vegetales.

El Plan Nacional de Ortofotografía Aérea incluye recursos LiDAR que pueden utilizarse para investigaciones territoriales. La cobertura, fecha y especificaciones de cada campaña deben comprobarse para el área concreta de estudio.

Fuentes de acceso: [PNOA](https://pnoa.ign.es/) y [Centro de Descargas del CNIG](https://centrodedescargas.cnig.es/).

## Resolución y referencia altimétrica

La selección de un modelo requiere considerar tanto su resolución horizontal como su exactitud vertical. Una cuadrícula más fina puede conservar detalles que desaparecen en productos generalizados, aunque también puede incorporar irregularidades o errores locales.

Para comparar elevaciones es necesario identificar el sistema de referencia horizontal y vertical. Las alturas elipsoidales y ortométricas no son equivalentes. Las transformaciones deben realizarse mediante procedimientos adecuados y quedar documentadas.

En la Sierra de Francia resulta habitual utilizar ETRS89 y la proyección UTM del huso 30 norte para análisis planimétricos. La referencia vertical debe comprobarse en los metadatos de cada producto.

Las celdas sin información también necesitan tratamiento explícito. Sustituirlas automáticamente por cero puede introducir depresiones artificiales, pendientes incorrectas y errores en los cálculos de drenaje.

Los modelos no deben seleccionarse únicamente por el tamaño de sus archivos o por su apariencia visual. La pregunta de investigación determina qué características resultan necesarias.

## Cumbres, prominencia y aislamiento

Los modelos de elevación permiten investigar la configuración de las montañas y sus relaciones con las elevaciones próximas.

La altitud absoluta describe la posición vertical respecto a una referencia. La prominencia topográfica expresa cuánto se eleva una cumbre sobre el collado clave que la conecta con terreno más alto. El aislamiento describe la distancia horizontal hasta terreno de mayor elevación.

Estas magnitudes responden a preguntas diferentes. Una montaña puede ser elevada y presentar una prominencia moderada si forma parte de un cordal continuo.

Los expedientes del Atlas identifican la Hastiala con una altitud de 1.735 metros en el Nomenclátor Geográfico Básico de España. En la Peña de Francia, la señal geodésica número 52700 presenta una altitud de 1.727,251 metros sobre su emplazamiento en la torre.

La comparación de estos valores requiere distinguir la cota natural de la altura de una señal instalada sobre una construcción. Un modelo del terreno puede aportar información complementaria, pero no sustituye automáticamente un levantamiento geodésico.

No se han calculado aquí prominencias ni aislamientos de las cumbres serranas.

Véanse [Cumbres](/geografia/orografia/cumbres/) y [Geografía de la Peña de Francia](/lugares/pena-de-francia/geografia-territorio/).

## Pendientes y orientación de las laderas

La pendiente expresa la variación de altura respecto a la distancia horizontal. Puede representarse mediante grados o porcentajes. Ambas unidades están relacionadas, pero sus valores numéricos no son intercambiables.

Una pendiente de 45 grados corresponde a un desnivel igual a la distancia horizontal y, por tanto, a una pendiente del 100 %. Este ejemplo es geométrico y no describe una ladera serrana concreta.

La orientación indica hacia qué dirección desciende una superficie. Su estudio permite analizar diferencias potenciales de insolación, temperatura y humedad.

Las umbrías y solanas de Las Batuecas constituyen un ámbito especialmente interesante para relacionar orientación y distribución de la vegetación. Sin embargo, la exposición solar real depende también de las sombras proyectadas por el relieve circundante, la estación y la cobertura vegetal.

El cálculo de pendientes depende del tamaño de celda y del algoritmo utilizado. Una superficie abrupta puede aparecer suavizada en un modelo de baja resolución. Los resultados deben interpretarse atendiendo a esa escala.

Véanse [Laderas](/geografia/geomorfologia/laderas/) y [Microclimas](/geografia/climatologia/microclimas/).

## Perfiles topográficos y recorridos

Un perfil topográfico representa la variación de elevación a lo largo de una línea. Puede utilizarse para estudiar un cordal, una carretera, un camino o una sección transversal de un valle.

Para construirlo es necesario definir el trazado y extraer las alturas del modelo mediante un procedimiento documentado. La separación entre puntos de muestreo debe ser coherente con la resolución del terreno.

El desnivel entre los extremos no equivale al ascenso acumulado. Un recorrido que atraviesa varias depresiones puede presentar un ascenso considerable aunque termine a una altitud próxima a la de partida.

El ruido altimétrico y las irregularidades del modelo pueden aumentar artificialmente los valores acumulados. Los procedimientos de suavizado deben explicarse, porque pueden eliminar también variaciones reales.

Los itinerarios documentados entre La Alberca, la Peña de Francia y Monsagro ofrecen posibilidades de aplicación. Antes de calcular perfiles destinados al visitante deben comprobarse los trazados y distinguirse los recorridos señalizados de las reconstrucciones históricas.

Un perfil obtenido de un modelo no informa por sí solo sobre el estado del camino, la dificultad técnica o las restricciones de acceso.

## Cuencas hidrográficas y circulación superficial

Los modelos de elevación permiten estimar la dirección del flujo superficial y delimitar superficies que aportan agua hacia un punto determinado.

Los algoritmos habituales asignan direcciones de drenaje a las celdas según las alturas próximas. A partir de esas direcciones puede calcularse la acumulación de flujo y obtenerse una red hidrográfica potencial.

La preparación del modelo puede incluir el tratamiento de depresiones y obstáculos. No todas las depresiones son errores: algunas representan formas reales del terreno. Las carreteras, puentes y obras de drenaje también pueden alterar la representación digital de la circulación del agua.

Las cuencas del río Francia, Las Batuecas y el Alagón constituyen ejemplos relevantes para aplicar estas técnicas. La divisoria entre Duero y Tajo proporciona una escala adicional de análisis.

Las delimitaciones obtenidas deben contrastarse con cartografía hidrográfica oficial y observaciones del terreno. El modelo representa fundamentalmente la geometría superficial y no permite identificar por sí solo las áreas de recarga subterránea.

Véanse [Cuencas](/geografia/hidrografia/cuencas/) y [Divisorias](/geografia/orografia/divisorias/).

## Cuencas visuales y paisaje

Una cuenca visual representa las superficies potencialmente visibles desde una posición definida, considerando la geometría del modelo y determinados parámetros del observador.

La Peña de Francia ofrece una aplicación especialmente interesante por su posición elevada y su importancia cultural. Un análisis podría estudiar las relaciones visuales entre el santuario, los cordales y diferentes asentamientos.

La altura del observador y la posición exacta del punto de observación influyen en el resultado. No es equivalente calcular la visibilidad desde el terreno natural, una terraza o una torre.

Un modelo del terreno puede representar una visibilidad teórica que ignore obstáculos como árboles y edificios. Incluso utilizando un modelo de superficies, las condiciones atmosféricas y la vegetación estacional pueden modificar la visibilidad efectiva.

La identificación de un pueblo como potencialmente visible no garantiza que pueda reconocerse a simple vista. La distancia y las condiciones de iluminación también intervienen.

No se han generado cuencas visuales de la Peña ni de otros miradores en esta monografía.

## Relieve, patrimonio y aprovechamientos

Los modelos de alta resolución pueden contribuir a reconocer estructuras que resultan difíciles de identificar en fotografías convencionales. Los bancales, muros y antiguos caminos pueden dejar pequeñas discontinuidades en la superficie del terreno.

En Villanueva del Conde, la relación entre el caserío y los terrenos agrícolas próximos al arroyo de Chepetel ofrece una posibilidad de estudio mediante perfiles y análisis de pendientes.

El sombreado del relieve puede facilitar la identificación de formas lineales. Conviene utilizar diferentes direcciones de iluminación simulada, porque una única orientación puede ocultar estructuras paralelas a la dirección de la luz.

La detección de una forma no determina su origen, antigüedad o función. Una alineación puede corresponder a una terraza agrícola, un camino, una estructura geológica o una modificación reciente.

Los resultados deben contrastarse con expedientes patrimoniales y observaciones de campo. Las localizaciones arqueológicas sensibles requieren además criterios específicos de protección antes de cualquier publicación.

## Protocolo de análisis reproducible

Una investigación del Atlas debería definir primero su pregunta, el ámbito territorial y el nivel de detalle necesario. A continuación debe seleccionar el producto de elevaciones adecuado y conservar sus metadatos.

La preparación incluye comprobar el sistema de referencia, las unidades verticales, la extensión y las celdas sin información. Cuando se combinen varios archivos, deben verificarse sus uniones y posibles diferencias entre campañas.

Cada operación necesita registrar sus parámetros. En un cálculo de pendiente interesa conocer el algoritmo y la resolución; en una cuenca visual, la posición y altura del observador; en una delimitación hidrográfica, el tratamiento de depresiones y el punto de salida.

Los resultados deben conservarse separados de los datos originales. También conviene guardar los procedimientos o scripts utilizados, las versiones de las herramientas y los criterios de validación.

Una comprobación mediante fuentes independientes permite detectar errores antes de publicar cifras o mapas. La incertidumbre debe expresarse de forma proporcional a la calidad de los datos y al objetivo de la investigación.

## Fuentes y continuidad del Atlas

Los productos del [CNIG](https://centrodedescargas.cnig.es/), los recursos del [IGN](https://www.ign.es/) y la documentación de [PNOA](https://pnoa.ign.es/) constituyen referencias para seleccionar modelos digitales y nubes de puntos. Herramientas como [QGIS](https://qgis.org/) y GRASS GIS permiten desarrollar procedimientos de análisis espacial.

La presente monografía establece una base metodológica y recupera referencias de expedientes existentes. No se han descargado modelos, procesado nubes de puntos ni calculado pendientes, prominencias, perfiles o cuencas visuales reales. Los ejemplos territoriales constituyen aplicaciones propuestas.

El valor de estos modelos para la Sierra de Francia reside en su capacidad de conectar diferentes investigaciones mediante una representación común del relieve. Su incorporación efectiva deberá conservar la trazabilidad de los datos y distinguir las mediciones verificadas de las interpretaciones pendientes.

[Cartografía territorial](/geografia/cartografia/) · [Orografía](/geografia/orografia/) · [Hidrografía](/geografia/hidrografia/) · [Paisajes](/geografia/paisajes/)
