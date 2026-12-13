# Diagnóstico Clínico Automático de Neumonía y Tromboembolia Pulmonar en Google Cloud

Migración a Google Cloud Platform (GCP) de la tesis *"Diagnóstico Clínico Automático de Enfermedades Respiratorias a partir del Expediente Clínico Electrónico"* (Sinhué Siordia Millán, Universidad de Guadalajara, 2022): un proceso de punta a punta que va desde los documentos clínicos en PDF hasta modelos de machine learning que sugieren un diagnóstico.

* Artículo de referencia: [Siordia-Millán, S., et al. “Pneumonia and Pulmonary Thromboembolism Classification Using Electronic Health Records.” Diagnostics, 12(10), 2536, 2022.](https://www.mdpi.com/2075-4418/12/10/2536)

## 1. Contexto (AS-IS)

La neumonía y la tromboembolia pulmonar (TEP) comparten síntomas (tos, falta de aire, dolor torácico), por lo que distinguirlas es difícil y depende de revisar mucha información del expediente clínico. La tesis demostró que es posible apoyar ese diagnóstico de forma automática, analizando en español dos fuentes de un mismo paciente:

* **Notas clínicas** (ingreso y egreso): texto libre escrito por el médico.
* **Resultados de laboratorio y exploración clínica**: valores numéricos (biometría hemática, química clínica, coagulación, gasometría, signos vitales).

El estudio se hizo con **173 expedientes** del Centro Médico Nacional de Occidente del IMSS (61 TEP, 73 neumonía y 39 de control), bajo el protocolo de ética R-2021-785-035.

### Cómo funciona hoy

| Etapa | Solución actual |
|---|---|
| Obtención de datos | Los PDF se copian a mano desde un servidor privado a carpetas locales |
| Extracción | Programa en Python (`pdfplumber`, `pdfminer.six`) con archivos intermedios `.pickle` |
| Almacenamiento | Base de datos MySQL 8.0 local; exportaciones a `.csv` |
| Modelos de laboratorio | Orange 3 (Naïve Bayes, SVM, árboles, Random Forest, AdaBoost, red neuronal) |
| Modelo de texto | Word embeddings FastText (archivos de 28 GB) + red BiLSTM en Keras |
| Modelo combinado | Concatenación de texto vectorizado y laboratorios en la misma BiLSTM |
| Infraestructura | Una sola laptop (16 GB de RAM, GPU de 4 GB) |

### Resultados de referencia (TEP vs. neumonía)

| Datos | Modelo | Resultado |
|---|---|---|
| Laboratorios | Naïve Bayes | AUC 87.0 % |
| Notas clínicas | BiLSTM | F1 promedio 55.9 % |
| Notas + laboratorios | BiLSTM | F1 promedio 63.4 % (mejor corrida: 80.9 %) |

### Limitaciones

* **Proceso manual y no repetible:** cada paso se ejecuta a mano, en una sola computadora.
* **No escala:** agregar expedientes implica repetir todo el proceso; la laptop limita el tamaño de los modelos.
* **El texto se aprovecha poco:** los embeddings se entrenaron con texto de España y la BiLSTM rinde por debajo de los laboratorios.
* **Sin trazabilidad ni gobierno:** datos sensibles dispersos en archivos locales, sin control de accesos, versiones ni monitoreo.
* **Sin camino a IA generativa:** las notas no quedan disponibles para búsqueda semántica ni para un LLM.

## 2. Diagrama (TO-BE)

Arquitectura 100 % en Google Cloud: los PDF se archivan, un proceso automático los convierte en datos, y con esos datos se entrenan tres modelos que se comparan entre sí.

![Diagrama de arquitectura](diagrama.png)


### Componentes y justificación

| Capa | Servicio de GCP | Para qué se usa |
|---|---|---|
| Archivo | **Cloud Storage** | Guarda los PDF originales. Se consultan muy poco: solo cuando el ETL los procesa |
| Ingesta | **Pub/Sub** | Avisa que llegó un PDF nuevo al bucket y desacopla la carga del procesamiento |
| ETL | **Cloud Run** | Clasifica cada PDF (nota de ingreso, nota de egreso o laboratorio) y extrae sus campos reutilizando la lógica de la tesis |
| Anonimización | **Sensitive Data Protection (Cloud DLP)** | Detecta y enmascara nombres, fechas y otros datos personales dentro del texto libre antes de guardarlo |
| Base de datos | **BigQuery** | Un solo servicio con dos tipos de tablas. **Estructuradas:** pacientes, notas y resultados de laboratorio; reemplazan a MySQL y a los `.csv`. **Vectorial:** cada fragmento de nota con su texto y su embedding, consultable con la búsqueda vectorial de BigQuery; sirve para entrenar y para RAG |
| Embeddings | **Vertex AI** | Convierte el texto clínico en vectores con un modelo multilingüe |
| Modelo de laboratorios | **BigQuery ML** | Clasificador XGBoost (`BOOSTED_TREE_CLASSIFIER`) entrenado con SQL |
| Modelos de texto e híbrido | **Vertex AI** | Entrenamiento, registro y despliegue del Transformer y del modelo híbrido |
| RAG + LLM | **Gemini API** | Responde con base en los expedientes más parecidos recuperados de la base vectorial |
| Visualización | **Looker Studio** | Tablero con las métricas de cada modelo (AUC, F1, precisión, recall) |

### Los cuatro enfoques a comparar

| # | Enfoque | Datos de entrada | Reemplaza a |
|---|---|---|---|
| 1 | **Transformer** preentrenado en texto clínico en español y ajustado a la tarea | Notas clínicas (base vectorial) | FastText + BiLSTM |
| 2 | **XGBoost** | Laboratorios y exploración clínica | Modelos de Orange 3 |
| 3 | **Híbrido**: embedding de la nota + variables de laboratorio en un mismo clasificador | Ambas fuentes | BiLSTM con datos concatenados |
| 4 | **RAG + LLM** | Base vectorial + Gemini | — |

Todos se evalúan con las mismas particiones de pacientes y las mismas métricas de la tesis, para que la comparación sea justa.

## 3. Ejecución en Pasos

1. **Carga.** Los PDF de notas clínicas y laboratorios se suben al bucket de **Cloud Storage**.
2. **Aviso.** El bucket publica un mensaje en **Pub/Sub** por cada archivo nuevo.
3. **Extracción.** **Cloud Run** recibe el mensaje, identifica el tipo de documento, y extrae los campos.
4. **Anonimización.** El NSS se sustituye por un identificador sin significado y **Sensitive Data Protection** enmascara los datos personales que aparezcan dentro del texto de las notas.
5. **Carga estructurada.** Los resultados de laboratorio y la exploración clínica se insertan en tablas de **BigQuery**.
6. **Carga vectorial.** El texto de las notas se divide en fragmentos, **Vertex AI** genera el embedding de cada uno y ambos se guardan en la tabla vectorial de **BigQuery**.
7. **Preparación.** Consultas SQL en BigQuery replican la limpieza de la tesis: descartar variables con demasiados faltantes, imputar valores, eliminar variables redundantes y fijar las particiones de entrenamiento y prueba por paciente.
8. **Modelo de laboratorios.** **BigQuery ML** entrena el clasificador XGBoost.
9. **Modelo de texto.** **Vertex AI** ajusta el Transformer con las notas leídas desde la base vectorial.
10. **Modelo híbrido.** **Vertex AI** entrena un clasificador que combina el embedding de la nota con las variables de laboratorio.
11. **Evaluación.** Las métricas de los tres modelos se escriben en BigQuery y se muestran en **Looker Studio**.
12. **Uso.** El mejor modelo se publica en un endpoint de **Vertex AI**: recibe un expediente nuevo y devuelve el diagnóstico sugerido.
13. **RAG + LLM.** Ante un caso nuevo se buscan los expedientes más parecidos en la base vectorial y **Gemini** propone un diagnóstico razonado, que se compara contra los tres modelos.
