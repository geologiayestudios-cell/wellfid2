# Nota técnica de uso interno · Honduras 2.0

## Profundidad

Las referencias de producción son parámetros agregados, sin coordenadas ni valores de pozos individuales. El inventario de origen conserva 237 antecedentes seleccionados, concentrados en el centro del país. Los datos corresponden a profundidades finales. No documentan sistemáticamente la primera entrada de agua o el punto de máxima rentabilidad.

Cada unidad superficial se vincula a una familia en unidades.py. La unidad regional tiene preferencia y, si falta, se consulta la geología general. La formación productora puede diferir de la cartografiada. Los análogos de rocas con pocos datos se combinan con la distribución general de pozos en roca. Las volcanitas usan como referencia el Grupo Padre Miguel y las metamórficas se aproximan por roca cristalina. La permeabilidad real depende de la fracturación, alteración y otros rasgos locales.

Para generar criterios.json se tomaron percentiles 10, 50 y 90 de profundidad en metros. La población base es la serie entera para Qal y ND, y los casos en roca para los demás grupos. Se mezcla con la distribución de la familia, peso mínimo entre 1 y n/15. Se subdivide por desnivel inferior a 40 m o desde 40 m en 33 × 33 celdas. Con al menos 8 registros en la subdivisión se mezcla con sus percentiles con peso mínimo entre 1 y n/24. Se redondea la mediana a 5 m y los extremos hacia fuera dejando al menos 15 m a cada lado antes de redondear. El rango sirve para planear, sin interpretación de intervalo de confianza. El inventario individual se conserva fuera del producto. La referencia local se etiqueta solo en celdas UTM de 10 km con diez o más antecedentes de esa unidad, sin efecto sobre la cifra central.

Para formaciones asignadas a Kva o Tpm en 8 km del centro de referencia de Tegucigalpa, se promedia el objetivo y la profundidad histórica de 90 m de la tabla SANAA recogida por JICA, p. 7-7, redondeando a 5 m. El radio y el peso son hipótesis del piloto sin calibración independiente. Esta fuente no se generaliza a todo Honduras.

## Ubicación

La búsqueda en WGS84 / UTM 16N compara centros de celdas de 30 m, puntos interiores y el centroide si es interior. Solo se conservan candidatos dentro del contorno y el territorio cartografiado. Se descarta el agua de la geología o la detectada al menos diez meses en la capa de 2021. La presencia estacional se penaliza. Se evalúan la familia geológica, pendiente, relieve, posición topográfica y margen al borde. La puntuación de selección es una heurística de preselección, sin calibración de productividad. Los pesos y los umbrales se detallan en motor.py. El desempate privilegia la cercanía al centro. Una parcela muy pequeña o con poca diferenciación devuelve un punto de referencia.

Cada archivo hn0 a hn5 codifica, por sectores de oeste a este, la pendiente por clases con cortes en 4, 9, 16 y 25 grados, el desnivel desde 40 m, los resaltes y depresiones de más de 10 m respecto a la media, y la estacionalidad. Los códigos 128, 254 y 255 indican respectivamente falta de relieve, exterior y agua persistente. La geología y el límite se comprueban también como vectores. El fondo de pantalla es de menor resolución. Las fallas regionales no se ponderan en esta edición porque su proximidad aportó poca evidencia en la validación anterior.

## Comprobación

La validación interna dejó fuera un bloque cuadrado cada vez y separó los conjuntos de ajuste y prueba al menos 1 km. Con lados de 5, 10 y 20 km, el error absoluto medio de profundidad fue de 16.27, 16.36 y 17.88 m. La mediana general del entrenamiento dio 16.16, 16.16 y 17.98 m. Se evaluó la regla agregada, sin el ajuste documental de Tegucigalpa. La diferencia observada no demuestra una ventaja predictiva consistente. La precisión nacional, el ajuste de la capital y la elección del punto dentro del predio requieren validación independiente. Los ensayos por departamento verifican funcionamiento y geometría, no productividad.

Para actualizar la aplicación, recalcular los agregados en un entorno privado y sustituir los parámetros y controles regionales con una versión revisada. Nunca importar el inventario de pozos al cliente ni al repositorio de despliegue.
