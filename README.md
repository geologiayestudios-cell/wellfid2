# HYDROSAFE · WellFinder Honduras 2.0

Aplicación de recomendaciones preliminares de perforación para Honduras. La versión 2.0 se distribuye completa y sin registros individuales. Se entrega para instalar en un repositorio privado.

## Migración desde la versión 1

1. Restringe primero el repositorio antiguo y la aplicación anterior si aún son públicos. Incluye cualquier duplicado que conserve datos. Las copias públicas previas o descargadas no se revocan al restringir el acceso.
2. Crea en GitHub un repositorio nuevo **privado**, por ejemplo `wellfind-nacional`. Evita clonar o bifurcar la versión anterior porque conservarías el historial con los datos originales. Extrae el ZIP y sube todo su contenido a la raíz del nuevo repositorio. Deben aparecer juntos app.py, motor.py, unidades.py, salida.py, requirements.txt y las carpetas cliente, datos, ejemplos, tests y .streamlit. Conserva los nombres exactos. Si GitHub omite el directorio oculto, crea .streamlit/config.toml con el contenido incluido.
3. En [Streamlit Community Cloud](https://share.streamlit.io/) crea una aplicación con el repositorio nuevo, rama main, entrada app.py y Python 3.14. Las pruebas de esta entrega usaron 3.14.11. El archivo requirements.txt incluye la corrección de pandas. Deja la aplicación privada mientras verificas el resultado. El programa no implementa cuentas propias.
4. Con una sesión de cliente verifica la consulta, el mapa y las descargas. Da acceso a la aplicación únicamente a las personas autorizadas y evita concederles acceso al repositorio. Desactiva la aplicación 1.0 cuando completes la transición. Si necesitas conservar el dominio comprueba su disponibilidad antes de retirar el despliegue anterior.

La nueva aplicación usa la carpeta cliente en lugar de mapa. Nunca copies a ella datos.js, archivos CSV, GeoPackage ni material de trabajo. El navegador puede leer los archivos de cliente. Los criterios y la cartografía de cálculo se cargan en el servidor desde datos. La aplicación genera en memoria PDF y KMZ de la consulta. No exporta hojas de cálculo ni historiales de pozos.

## Ejecución local

En Windows, extrae los archivos en una carpeta nueva y ejecuta Iniciar_Windows.bat con el lanzador py y Python de 64 bits 3.14 o 3.12. El primer inicio instala las bibliotecas. También puedes activar un entorno virtual nuevo y ejecutar desde la carpeta raíz

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m streamlit run app.py --server.address 127.0.0.1
```

## Cómo consultar

- Introduce latitud y longitud WGS84 o coordenadas UTM 16N o 17N y pulsa Localizar punto. El radio cero mantiene la coordenada solicitada. Con radio positivo, hasta 5 km, el programa puede seleccionar un punto diferente dentro del círculo. Un círculo puede incluir terrenos de terceros.
- Con KML o KMZ, pulsa Localizar archivo. Se toma un punto o la unión de los polígonos, incluidos los huecos. Si hay puntos y polígonos se usan los polígonos. Se lee el primer KML incluido en el KMZ. Límite de 10 MB y 400 km² en la caja envolvente, con una dimensión máxima de 40 km. Para delimitar un predio usa Predio y cierra el contorno sobre su primer vértice. Usa huecos en el KML para excluir zonas no disponibles.
- Pulsa Analizar emplazamiento. El marcador naranja señala la propuesta, la coordenada solicitada o un punto de referencia cuando no se identifica un sector preferente. Las cifras de coordenadas sirven para navegación. La malla de 30 m y la geología regional no ofrecen precisión de replanteo.
- Para una prueba fuera del piloto usa ejemplos/Tegucigalpa.kml con radio de 1,000 m. La ubicación es ilustrativa y no supone autorización para perforar.
- El visor local no requiere un proveedor externo. Si activas Satélite, el navegador solicita las imágenes del sector a Esri. Los archivos de entrada se procesan temporalmente en el servidor.

## Alcance

La recomendación de profundidad es un objetivo de exploración. Antes de invertir, verifica la geología local, disponibilidad de terreno, accesos, instalaciones, distancias sanitarias, permisos, inundabilidad y salinidad. La aplicación no conoce esos límites salvo los contornos y huecos que le proporciones. Verifica las entradas de agua y el rendimiento durante la perforación. No estima una probabilidad de éxito ni un caudal sostenible.

El alcance comprende el territorio terrestre representado en el límite disponible. Puede haber omisiones en pequeños cayos, bordes de costa o superficies de agua. No se requiere un pozo cercano. En zonas sin unidad identificable se emite una estimación general con advertencia. En agua cartografiada o fuera del país se pide cambiar de emplazamiento.

## Créditos

- Cartografía geológica regional y general e inventario de referencia proporcionados por HYDROSAFE. Escala original de las unidades pendiente de confirmar.
- Relieve derivado de [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/), Mapzen y AWS Open Data, SRTM y GMTED2010 cortesía del USGS. [Créditos](https://github.com/tilezen/joerd/blob/master/docs/attribution.md).
- Límite HND-ADM0-56280076 de [geoBoundaries](https://www.geoboundaries.org/api/current/gbOpen/HND/ADM0/), fuente OpenStreetMap y Wambacher, año de referencia 2017. © OpenStreetMap contributors, [ODbL 1.0](https://www.openstreetmap.org/copyright). Se incluye la copia GeoJSON del límite.
- [Global Surface Water](https://global-surface-water.appspot.com/download), EC JRC / Google, 2021, seasonality v1.4. J.-F. Pekel y colaboradores, Nature 540, 418–422 (2016), doi:10.1038/nature20584. No representa las condiciones de agua en tiempo real.
- [JICA, análisis de acuíferos de Tegucigalpa](https://openjicareport.jica.go.jp/pdf/11826625_02.pdf), página impresa 7-7. Imagen opcional Esri World Imagery. Leaflet y Leaflet.draw, licencias en cliente.
