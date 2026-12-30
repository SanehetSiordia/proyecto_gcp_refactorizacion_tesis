# 📋 Plan de migración a GCP: fases 1 a 4 (Origen → Vectorización y base de datos)

> Plan de trabajo para reestructurar el proyecto de tesis *"Diagnóstico Clínico Automático de Enfermedades Respiratorias a partir del Expediente Clínico Electrónico"* (2022) hacia la arquitectura de [objetivo/README.md](objetivo/README.md) y [objetivo/diagrama.excalidraw](objetivo/diagrama.excalidraw).
>
> **Alcance de esta etapa:** fases **1. Origen**, **2. Archivo**, **3. Procesamiento automático** y **4. Vectorización y base de datos**. Los modelos (fase 5) y los resultados (fase 6) quedan fuera, pero el diseño de datos ya contempla sus restricciones: no usar información de egreso como entrada, particiones por paciente y trazabilidad.
>
> **Forma de trabajo:** este documento no contiene código. Tú escribes y ejecutas cada paso (sección 9) y lo revisamos juntos antes de avanzar al siguiente.

---

## Índice

1. [Diagnóstico del estado actual (AS-IS)](#1-diagnóstico-del-estado-actual-as-is)
2. [Arquitectura objetivo del alcance (TO-BE fases 1-4)](#2-arquitectura-objetivo-del-alcance-to-be-fases-1-4)
3. [Decisiones de diseño y alternativas descartadas](#3-decisiones-de-diseño-y-alternativas-descartadas)
4. [Modelo de datos en BigQuery](#4-modelo-de-datos-en-bigquery)
5. [Diseño del software (OOP y modular)](#5-diseño-del-software-oop-y-modular)
6. [Seguridad, privacidad y cumplimiento](#6-seguridad-privacidad-y-cumplimiento)
7. [Optimización de costos](#7-optimización-de-costos)
8. [Reproducibilidad, calidad y operación](#8-reproducibilidad-calidad-y-operación)
9. [Hoja de ruta paso a paso](#9-hoja-de-ruta-paso-a-paso)
10. [Decisiones pendientes y riesgos](#10-decisiones-pendientes-y-riesgos)
11. [Anexo: correspondencia del código actual con los módulos nuevos](#11-anexo-correspondencia-del-código-actual-con-los-módulos-nuevos)

---

## 1. Diagnóstico del estado actual (AS-IS)

### 1.1 Inventario del repositorio local

| Carpeta | Rama de GitHub | Qué hace | Estado |
|---|---|---|---|
| `clinicalData_recopilation/` | `PDFrecopilation` | Clasifica los PDF, extrae campos con regex, guarda `.pickle` y carga a MySQL | Lógica valiosa (regex de cada plantilla), pero con un menú interactivo, rutas de Windows fijas y funciones de 200 a 400 líneas |
| `clinicalData_analysis/` | `NLPanalysis` | Lee de MySQL, limpia el texto (NLTK), aplica FastText y entrena la BiLSTM | Fuera de alcance, salvo la consulta que arma el texto y las etiquetas |
| `DT_labs/` | `DTanalysis` | Árboles de decisión con los CSV de laboratorio | Fuera de alcance (fase 5) |
| `MySQL_Extraction/` | — | Une notas y laboratorios en MySQL y exporta a CSV | Se reemplaza por vistas en BigQuery |
| `Esquemas/` | — | Volcado (dump) de MySQL 8 con 12 tablas y datos | **Sirve como referencia para comprobar que la migración no pierde datos** |
| `MODELADO BD/` | — | Modelo entidad-relación v1.2 (drawio, docx, xlsx) | Base del modelo nuevo |
| `0-ULTIMOS_PDFS/DatosClinicos/` | — | PDF ya clasificados: 215 ingreso, 143 interconsulta, 220 egreso, 378 laboratorio, 20 otros (976 en total) | Fuente de la carga histórica (backfill) |

### 1.2 Flujo actual

1. Los PDF se copian a mano a `6-Sin_Evaluar`.
2. `pdfsOrganizar` lee cada PDF con pdfminer y lo clasifica por título:
   * "nota inicial urgencias / nota de ingreso" → ingreso
   * "nota interconsulta" → interconsulta
   * "nota de egreso / pre-alta" → egreso
   * "hoja de resultados" → laboratorio
   * cualquier otro → otros
3. Cada archivo se renombra como `NSS_Tipo.pdf`. Las notas de egreso se separan además por diagnóstico, comparando sus códigos CIE-10.
4. `pdfsNotaInicial`, `pdfsLaboratorio` y `pdfsNotaEgreso` extraen los campos (pdfminer para notas, pdfplumber para laboratorios) en diccionarios, que se guardan en `.pickle`.
5. `DBmanager` carga los pickles a MySQL y omite las llaves que ya existen.

### 1.3 Modelo de datos actual (MySQL)

* `paciente(nss)`
* `nota_inicial(nss, fecha_ingreso, …texto…, signos vitales, diagnostico_inicial)`
* `nota_egreso(nss, fecha_egreso, …texto…, signos vitales, diagnostico_final)`
* `laboratorio(nss, folio_orden, fecha_orden, edad, servicio_solicita)`
* 8 tablas de estudios con la misma estructura `(nss, folio_orden, determinacion, resultado, unidad, valor_normal)`:
  * hematologia
  * coagulaciones
  * quimica_clinica (incluye la gasometría)
  * inmunologia
  * inmuno_infecto
  * drogas_terapeuticas
  * medicina_nuclear
  * pruebas_especiales
* La **nota de interconsulta** está en el modelo ER, pero **no se implementó** en MySQL.

### 1.4 Hallazgos que el plan debe resolver

| # | Hallazgo | Impacto | Cómo se atiende |
|---|---|---|---|
| H1 | El **NSS (identificador real)** es la llave primaria y aparece en nombres de archivo, CSV, pickles, `.txt` de depuración, `Expedientes Ejemplos/` y en el xlsx del modelo | Datos personales sin anonimizar en la laptop y quizá en GitHub | Paso 1 (higiene) y seudonimización en el paso 5. **Revisión del 2026-12-12:** el repositorio público de GitHub **no contiene ni contuvo** NSS ni texto clínico (5 ramas, 33 commits revisados); el problema está solo en la laptop |
| H2 | Falta `TextFiles/CodigosCIE10.txt` (lo usa `codesCIE10()` para etiquetar), y no está en el repositorio | No se pueden reproducir las etiquetas | Recuperarlo o reconstruirlo como catálogo versionado (paso 4). ✅ **Resuelto:** el archivo existe en GitHub (rama `PDFrecopilation`, `TextFiles/CodigosCie10.txt`) con tres grupos: Neumonía (B01x, J10-J18, J20, J22, J85, P23), Embolia (I26X, I749, I828, I829) y Control (E660, E039, G473, Z540, Z98x). Será la semilla de `cat_cie10` en el paso 4 |
| H3 | El NLP usó `nota_egreso.resumen_evolucion` como texto de entrada | **Fuga de la respuesta:** el diagnóstico aparece en la egreso | En el modelo nuevo la egreso solo aporta la etiqueta, con la columna `uso_permitido` (sección 4) |
| H4 | `nss` y `folio_orden` están guardados como `double` | Riesgo de perder precisión o los ceros a la izquierda (los NSS empiezan con 0) | Se usan llaves `STRING` |
| H5 | Los valores de laboratorio son texto sucio: dos valores ("34.8 / 28.8"), `<0.05`, rangos por sexo, unidades con encoding roto ("Ámol/L"), unidades mezcladas con el ratio ("seg Ratio: 1.18") | Variables inconsistentes | Normalizador de laboratorios y catálogo de determinaciones (paso 6) |
| H6 | Conteos que no cuadran: 173 expedientes (61 TEP / 73 neumonía / 39 control) contra 161 (27 controles) | No hay una línea base clara para validar | Conciliar con el dump de MySQL en el paso 4 |
| H7 | Credenciales de MySQL capturadas a mano, sin manejo de secretos | — | Desaparece: BigQuery con IAM, sin contraseñas |
| H8 | Proceso manual e interactivo (`input()`), rutas `\\` fijas, sin pruebas | No es repetible | Paquete Python orientado a objetos, contenedor y despliegue por eventos |
| H9 | Ética: el MDPI dice que hubo consentimiento informado y la tesis invoca la exención. Los PDF se borraron tras cargarlos | Llevarlos a la nube requiere que el protocolo lo cubra | ✅ **Resuelto (2026-12-12):** el protocolo permite guardar en la nube con acceso privado limitado a los integrantes del estudio, sin exigir residencia en México (ADR-000). Queda pendiente aclarar en la documentación la contradicción entre consentimiento y exención |

---

## 2. Arquitectura objetivo del alcance (TO-BE fases 1-4)

```mermaid
flowchart LR
  subgraph F1["1. Origen"]
    U["Responsable del estudio<br/>(carga autorizada)"]
  end
  subgraph F2["2. Archivo"]
    GCS[("Cloud Storage<br/>bucket raw · Coldline<br/>CMEK · privado")]
  end
  subgraph F3["3. Procesamiento automático"]
    PS["Pub/Sub<br/>topic pdf-arrived<br/>+ DLQ"]
    CR["Cloud Run<br/>ehr-etl<br/>clasifica · extrae · normaliza"]
    DLP["Sensitive Data Protection<br/>seudonimiza NSS · enmascara texto<br/>desplaza fechas"]
  end
  subgraph F4["4. Vectorización y base de datos"]
    STG[("BigQuery<br/>ehr_stg")]
    CORE[("BigQuery<br/>ehr_core<br/>tablas estructuradas")]
    VEC[("BigQuery<br/>ehr_vector<br/>chunks + embeddings")]
    EMB["Vertex AI Embeddings<br/>vía modelo remoto de BigQuery ML"]
  end
  U -->|gcloud storage cp| GCS
  GCS -->|OBJECT_FINALIZE| PS
  PS -->|push autenticado OIDC| CR
  CR -->|texto| DLP
  DLP -->|datos anonimizados| CR
  CR -->|Storage Write API| STG
  STG -->|SQL MERGE| CORE
  CORE -->|chunking SQL| VEC
  VEC <-->|ML.GENERATE_EMBEDDING| EMB
```

### 2.1 Recorrido de un documento

1. **Carga (fase 1→2).** El responsable sube el PDF al bucket `raw` con un **nombre opaco**: un UUID, nunca el NSS. Solo puede escribir con su cuenta (sin llaves descargadas).
2. **Aviso.** La notificación del bucket publica `OBJECT_FINALIZE` en Pub/Sub.
3. **ETL en Cloud Run.** Una suscripción *push* autenticada invoca el servicio, que:
   1. lee el PDF directo del bucket, en memoria, sin escribir a disco;
   2. calcula su `sha256` para que el proceso sea idempotente (no duplica si recibe el mismo archivo dos veces);
   3. clasifica el documento;
   4. extrae los campos con el parser de su tipo;
   5. normaliza los valores de laboratorio.
4. **Anonimización.** Antes de que algo salga de la memoria del servicio:
   * el NSS se sustituye por `patient_id` (seudónimo determinístico con llave de KMS);
   * las fechas se desplazan un número de días constante por paciente, para conservar los intervalos (por ejemplo, laboratorio a ≤7 días del ingreso);
   * el texto libre pasa por DLP (nombres, CURP, teléfonos, direcciones, NSS, matrículas de médicos).
5. **Carga a `ehr_stg`.** Se escriben las filas anonimizadas y un registro de ingesta en `ehr_ops`. Los errores van a `ehr_ops.quarantine` **sin contenido clínico**: solo el hash, el tipo y el motivo del error.
6. **Modelado.** Consultas `MERGE` idempotentes pasan los datos de `stg` a `core`: claves, deduplicación, catálogo de laboratorios y etiqueta CIE-10.
7. **Vectorización (por lote).** Un proceso SQL divide las notas en fragmentos (chunks) y llama a `ML.GENERATE_EMBEDDING` (Vertex AI) desde BigQuery. Los resultados se guardan en `ehr_vector.nota_chunk` con la versión del modelo de embeddings.
8. **Carga histórica.** Un **Cloud Run Job** recorre los 976 PDF ya existentes, pasando por la misma lógica que el servicio.

---

## 3. Decisiones de diseño y alternativas descartadas

| Tema | Decisión | Alternativa descartada | Por qué |
|---|---|---|---|
| Archivo de PDF | **Un bucket Coldline** con CMEK, versionado y retención | Standard + ciclo de vida | El volumen es de MB y cada PDF se lee 1 o 2 veces. El costo de recuperación de Coldline es despreciable. Hay que tener en cuenta el **mínimo de 90 días** de almacenamiento: no borrar ni sobrescribir antes |
| Disparo | **Notificación de GCS → Pub/Sub → push a Cloud Run** | Eventarc o Cloud Functions | Es lo que pide el diagrama. Pub/Sub da reintentos, una cola de mensajes fallidos (DLQ) y desacopla. Eventarc agregaría una capa sin beneficio a esta escala |
| Cómputo del ETL | **Cloud Run service** (`min-instances=0`) + **Cloud Run Job** para la carga histórica | Dataflow, GKE o una VM | Escala a cero y entra en la capa gratuita. Dataflow es excesivo para unos 1,000 PDF |
| Extracción de PDF | **Portar las regex de la tesis** (pdfminer.six / pdfplumber actualizados) | Document AI | Las plantillas del IMSS son fijas y la lógica ya está validada. Document AI cuesta por página y obligaría a re-etiquetar. Queda como opción si aparecen PDF escaneados |
| Anonimización | **DLP con plantillas versionadas** (inspect y de-identify). NSS con `CryptoDeterministicConfig` y llave envuelta en KMS; fechas con `DateShiftConfig` por paciente | Hash SHA sin llave o regex propias | Un hash sin llave del NSS (11 dígitos) se revierte por fuerza bruta. DLP es el servicio que exige el diagrama y lo deja auditable |
| Base de datos | **BigQuery** (estructurado + vectorial) | Cloud SQL, AlloyDB + pgvector o Vector Search | Un solo servicio sin servidor encendido. `VECTOR_SEARCH` basta para miles de chunks, y no hace falta índice vectorial con este volumen |
| Embeddings | **Modelo remoto de BigQuery ML** sobre Vertex AI (`ML.GENERATE_EMBEDDING`) | Llamar al SDK desde Cloud Run | Es por lotes, en SQL y reproducible. No hay infraestructura extra y la vectorización se puede repetir sin volver a leer los PDF |
| Modelo de embeddings | **`text-multilingual-embedding-002`** o **`gemini-embedding-001`** (se decide en el paso 8 con una evaluación pequeña de recuperación) | FastText de la tesis | Ambos son multilingües y tienen buen desempeño en español. Se fija la versión y la dimensión |
| Transformaciones SQL | Archivos SQL versionados ejecutados por un runner propio. **Opcional: Dataform** | dbt | Dataform es gratis y nativo de BigQuery si después queremos un DAG declarativo. No se necesita en el paso inicial |
| Infraestructura | **Terraform** con su estado en un bucket GCS | Clics en la consola | Reproducible, se puede revisar en cada PR y se puede destruir con un solo comando |
| CI/CD | **Cloud Build** o GitHub Actions con **Workload Identity Federation** | Llaves JSON de cuentas de servicio | Sin llaves de larga duración |
| Región | **`us-central1` (Iowa)** para todo: bucket, Pub/Sub, Cloud Run, DLP, KMS, Artifact Registry, BigQuery (dataset regional, no multirregión `US`) y la conexión con Vertex AI (decisión D1, cerrada) | `northamerica-south1` (México), multirregión `US` o varias regiones | Google la marca como región de **bajas emisiones de CO₂**. Está en el nivel de precios más bajo y tiene todos los servicios y modelos de Vertex AI. Usar una sola región evita costos de salida de datos y no hace falta residencia en México |

---

## 4. Modelo de datos en BigQuery

### 4.1 Datasets

| Dataset | Contenido | Quién accede | Datos personales |
|---|---|---|---|
| `ehr_ops` | Registro de ingesta, cuarentena, ejecuciones del pipeline | ETL (escritura), admins (lectura) | No: solo hashes y metadatos |
| `ehr_stg` | Extracción anonimizada, una tabla por tipo de documento, *append-only* | ETL (escritura), pipeline SQL (lectura) | Anonimizados |
| `ehr_core` | Modelo relacional limpio (4.2) | Investigadores (lectura) | Anonimizados. Las columnas de cuasi-identificadores (edad, fechas, género) llevan policy tags |
| `ehr_vector` | Fragmentos y embeddings (4.3) | Investigadores, y en el futuro RAG | Anonimizados |

Convenciones para todas las tablas:

* Clustering por `patient_id`. No hace falta particionar con este volumen; se activa por `fecha_ingreso` si crece.
* Columnas de linaje: `source_sha256`, `ingest_run_id`, `pipeline_version`, `loaded_at`.

### 4.2 `ehr_core`: tablas estructuradas

Evoluciona el modelo ER v1.2 y corrige H3 a H5.

| Tabla | Llave | Columnas principales | Origen |
|---|---|---|---|
| `paciente` | `patient_id` | `genero`, `edad_ingreso`, `cohorte_label`, `split_group` (reservada para la fase 5) | Seudónimo del NSS |
| `documento` | `doc_id` (= sha256) | `patient_id`, `doc_type` (INGRESO, INTERCONSULTA, EGRESO, LABORATORIO, OTRO), `fecha_doc` (desplazada), `gcs_uri` (opaca), `parser_version` | Una fila por PDF |
| `nota_ingreso` | `patient_id`, `fecha_ingreso` | Especialidad, motivo, interrogatorio\*, dx, plan\*, pronóstico, indicaciones\*, `diagnostico_inicial` | `nota_inicial` |
| `nota_interconsulta` | `patient_id`, `fecha_inter` | Especialidad, motivo, interrogatorio\*, dx, plan\*, indicaciones\* | **Nueva** (estaba en el ER y nunca se implementó) |
| `nota_egreso` | `patient_id`, `fecha_egreso` | Fechas, motivo, envío, dx de ingreso y de egreso, resumen\*, factores de riesgo, pronóstico, dx de defunción | `nota_egreso` |
| `signos_vitales` | `doc_id` | `estado_salud`, peso, talla, temperatura, FR, FC, **PA sistólica y diastólica (numéricas)**, IMC, SpO₂, glucosa capilar | Separadas de cada nota (ER v1.2); se conservan los NULL |
| `lab_orden` | `patient_id`, `folio_orden_hash` | `fecha_orden`, `edad`, `servicio_solicita`, `dias_desde_ingreso` | `laboratorio` |
| `lab_resultado` | `folio_orden_hash`, `determinacion_id` | `panel`, `resultado_raw`, `resultado_num`, `resultado_cmp` (`<`, `≤`, `>`), `unidad_norm`, `fuera_de_rango` | **Una tabla larga** en lugar de 8 tablas iguales |
| `cat_determinacion` | `determinacion_id` | `nombre_canonico`, `sinonimos[]`, `panel`, `unidad_canonica`, `rango_min`, `rango_max`, `rango_por_sexo` | Catálogo del docx; elimina la repetición de unidad y valor normal |
| `etiqueta_diagnostico` | `patient_id` | `label` (TEP, NEUMONIA, CONTROL, AMBOS, OTRO), `codigos_cie10[]`, `fuente` = EGRESO, `catalogo_cie10_version` | Regla de la tesis más el catálogo CIE-10 versionado (H2) |
| `cat_cie10` | `codigo` | `grupo` (NEUMONIA, TEP, CONTROL) | Sustituye a `CodigosCIE10.txt` |

\* Las columnas de texto libre ya llegan **enmascaradas por DLP**.

Vistas (sustituyen a `MySQL_Extraction` y a los CSV):

* `v_cohorte`: un registro por paciente con ingreso, al menos un laboratorio a ≤7 días, egreso con etiqueta ∈ {TEP, NEUMONIA, CONTROL}, y AMBOS excluido (criterios de la tesis).
* `v_labs_wide`: un PIVOT de `lab_resultado` por paciente (primera orden tras el ingreso), equivalente a la matriz de 91 columnas de la tesis.

### 4.3 `ehr_vector.nota_chunk`: tabla vectorial

| Columna | Tipo | Nota |
|---|---|---|
| `chunk_id` | STRING | `doc_id` + sección + índice |
| `patient_id`, `doc_id`, `doc_type`, `seccion` | STRING | Por ejemplo, `INGRESO/interrogatorio` |
| `chunk_index`, `n_tokens` | INT64 | |
| `texto` | STRING | Texto **anonimizado**, sin quitar stopwords ni aplicar stemming (los modelos de embeddings necesitan el texto natural) |
| `uso_permitido` | STRING | `MODELADO` para ingreso y para interconsulta anterior al egreso; **`SOLO_ETIQUETA`** para egreso, con lo que se evita la fuga H3 |
| `embedding` | ARRAY\<FLOAT64\> | Dimensión fija (por ejemplo 768) |
| `embedding_model`, `embedding_task_type`, `embedded_at` | STRING / TIMESTAMP | Por ejemplo `RETRIEVAL_DOCUMENT`. Permite volver a vectorizar con otro modelo sin ambigüedad |

Reglas de chunking:

* Se corta **primero por sección clínica**: motivo, interrogatorio, plan, indicaciones.
* Después, en ventanas de unos 300 a 500 tokens con un traslape de unos 50.
* Se normaliza Unicode (NFC), se corrige el encoding (µ, ñ, acentos) y se colapsan los espacios.

---

## 5. Diseño del software (OOP y modular)

### 5.1 Principios

* **Puertos y adaptadores (arquitectura hexagonal).** El dominio (parsers, normalizadores, reglas de etiqueta) no conoce GCP. Los adaptadores (GCS, DLP, BigQuery) se inyectan. Así todo se prueba en local con dobles de prueba (fakes) y **sin datos reales**.
* **Strategy + Registry** para los parsers: agregar un tipo de documento nuevo no toca el orquestador.
* **Un solo código y dos puntos de entrada:** el servicio HTTP (push de Pub/Sub) y el job/CLI (carga histórica y reprocesos).
* **Configuración declarativa** por ambiente (`dev`, `prod`): variables de entorno validadas. Sin rutas fijas ni `input()`.

### 5.2 Estructura propuesta del repositorio

```text
proyecto_gcp_refactorizacion_tesis/
├── README.md · README_PLAN.md · pyproject.toml · uv.lock · Dockerfile · .pre-commit-config.yaml
├── infra/terraform/
│   ├── envs/{dev,prod}/        # variables por ambiente
│   └── modules/{fundacion, project_base, kms, storage, pubsub, cloudrun, bigquery, dlp, iam, monitoring, budget,
│                artifact_registry, github_wif}
│                               # fundacion agrupa los módulos comunes a dev y prod
├── src/ehr_pipeline/
│   ├── config/                 # Settings
│   ├── domain/                 # Documento, NotaIngreso, NotaInterconsulta, NotaEgreso, SignosVitales,
│   │                           # LabOrden, LabResultado, Chunk, Etiqueta (modelos inmutables y validados)
│   ├── extraction/             # PdfTextExtractor (interfaz) → PdfMinerExtractor, PdfPlumberExtractor
│   ├── classification/         # DocumentClassifier
│   ├── parsing/                # BaseParser (abstracto) → IngresoParser, InterconsultaParser,
│   │                           # EgresoParser, LaboratorioParser · ParserRegistry · patterns/ (regex de la tesis)
│   ├── normalization/          # LabValueNormalizer, UnitNormalizer, VitalSignsNormalizer, TextNormalizer
│   ├── labeling/               # Cie10Catalog, LabelResolver
│   ├── privacy/                # Deidentifier (concreto) con dos puertos: Pseudonymizer → KmsPseudonymizer
│   │                           # y TextMasker → DlpTextMasker · fakes: HmacPseudonymizer, RegexTextMasker
│   ├── persistence/            # Repository, BlobReader, IngestionLedger (puertos) → BigQueryRepository,
│   │                           # GcsBlobReader · fakes en memoria
│   ├── vectorization/          # SectionChunker · (los embeddings se generan en SQL)
│   ├── pipeline/               # DocumentPipeline (orquesta los pasos 3-5, con idempotencia por IngestionLedger)
│   ├── entrypoints/            # http_app (push de Pub/Sub) · cli (backfill, reprocess, validate)
│   └── observability/          # logging estructurado sin datos personales, métricas, run_id
├── sql/
│   ├── ddl/                    # esquemas de ehr_ops, ehr_stg, ehr_core y ehr_vector
│   ├── transform/              # MERGE de stg a core, catálogos, vistas
│   ├── vector/                 # chunking, modelo remoto, generación de embeddings
│   └── quality/                # aserciones de calidad de datos
├── dlp/                        # plantillas inspect/de-identify como JSON versionado
├── tests/
│   ├── unit/                   # parsers con texto sintético, normalizadores, etiquetado
│   ├── integration/            # pipeline con fakes
│   └── fixtures/synthetic_pdfs/ # PDF sintéticos generados con la misma plantilla, sin datos reales
└── docs/                       # ADR (registros de decisiones), diccionario de datos, runbooks
```

### 5.3 Contratos clave (descripción, no código)

| Clase o interfaz | Responsabilidad | Entrada → salida |
|---|---|---|
| `PdfTextExtractor` | Obtener el texto del PDF en memoria | bytes → texto normalizado en minúsculas |
| `DocumentClassifier` | Decidir el tipo de documento por su título (regla de `pdfsOrganizar`) | texto → `DocType` |
| `BaseParser` | Extraer los campos de la plantilla. Cada parser declara su `doc_type` y su versión | texto → objeto de dominio con el NSS **todavía en claro** (solo en memoria) |
| `LabValueNormalizer` | Separar resultado, comparador, unidad y rango, y mapear al catálogo | fila cruda → `LabResultado` |
| `LabelResolver` | Asignar la etiqueta desde los códigos CIE-10 del egreso | `NotaEgreso` + `Cie10Catalog` → `Etiqueta` |
| `Deidentifier` | Seudonimizar el NSS, desplazar fechas y enmascarar texto libre. Es una clase concreta que combina dos puertos: `Pseudonymizer` (seudónimo, hash de identificadores y desplazamiento de fechas) y `TextMasker` (enmascarado del texto libre en una sola llamada por documento) | `RawDocumento` → `DocumentoAnonimizado`. **Es el único punto por el que los datos pueden salir del proceso** |
| `Repository` | Escribir en `stg` y en el registro de ingesta | objetos anonimizados → filas |
| `DocumentPipeline` | Orquestar extraer → clasificar → parsear → normalizar → anonimizar → persistir, con idempotencia por sha256 | evento GCS → resultado (OK, DUPLICADO o CUARENTENA) |

**Regla de tipos:** un objeto que todavía contiene el NSS es de un tipo distinto (`RawDocumento`) al que acepta `Repository` (`DocumentoAnonimizado`). Así, guardar datos sin anonimizar es imposible por diseño: `mypy --strict` lo rechaza (hay una prueba que lo comprueba) y el fake de `Repository` también lo rechaza en tiempo de ejecución.

---

## 6. Seguridad, privacidad y cumplimiento

### 6.1 Marco

* Protocolo IMSS **R-2021-785-035**: autoriza el almacenamiento en la nube con **acceso privado exclusivo para los integrantes del estudio** y sin restricción de residencia (los datos pueden estar en EE. UU.).
  * Implementación: un grupo de Google `ehr-study-members` es el **único** principal humano con acceso a los datos. Ninguna cuenta fuera del grupo recibe roles sobre el bucket ni sobre los datasets.
  * La membresía del grupo se revisa cada trimestre y al dar de baja a un integrante.
* LGPDPPSO (sujeto obligado del sector público) y **NOM-024-SSA3-2012**.
* Buenas prácticas: CIS GCP Foundations Benchmark y el principio de mínimo privilegio.
* Dejar constancia en ADR-000 de la autorización y de la ubicación elegida (`us-central1`).

### 6.2 Controles por capa

| Capa | Control |
|---|---|
| Cuenta y proyecto | **Cuenta institucional `@alumnos.udg.mx` dentro de la organización `udg.mx`** (corregido el 2026-12-12). Proyecto existente **`tesis-dbvector-llms`** (número 399054543935) = **prod** (datos reales). ✅ Segundo proyecto `tesis-dbvector-llms-dev` creado el 2026-12-21: permanente, igual a prod (CMEK, auditoría y alertas) y solo con datos sintéticos. Las políticas de organización las administra TI de la UdeG: se heredan y probablemente no las podemos cambiar, así que se revisan y se complementan con controles por recurso (ver 6.4). Verificación en dos pasos obligatoria en todas las cuentas con acceso. Un segundo `Owner` de respaldo |
| Cloud Storage | Bucket privado con UBLA y Public Access Prevention, **CMEK** (Cloud KMS), versionado y retention policy (opcionalmente Bucket Lock al cerrar el estudio). Nombres de objeto opacos. Es el **único lugar con datos identificables** |
| Pub/Sub | Push con **token OIDC** a Cloud Run (sin endpoint público sin autenticación), DLQ y retención corta. Los mensajes solo llevan metadatos del objeto |
| Cloud Run | `--no-allow-unauthenticated` e ingress interno o de Pub/Sub. Cuenta de servicio dedicada. Sin escritura a disco. Imagen desde Artifact Registry con escaneo de vulnerabilidades. Opcional: Binary Authorization |
| DLP | Plantillas versionadas en el repositorio. InfoTypes: `PERSON_NAME`, `MEXICO_CURP_NUMBER`, `PHONE_NUMBER`, `EMAIL_ADDRESS`, `STREET_ADDRESS`, `DATE_OF_BIRTH`, y **custom infoTypes** para el NSS (regex de 10-11 dígitos con contexto "nss"), la matrícula del médico y el folio. Llave de seudonimización en KMS (`CryptoDeterministicConfig`) |
| BigQuery | Solo datos anonimizados. CMEK en los datasets. IAM por dataset. **Policy tags (Dataplex)** en los cuasi-identificadores. Cuotas de bytes por consulta |
| Vertex AI | Solo recibe texto anonimizado. La conexión de BigQuery tiene su propia cuenta de servicio con `aiplatform.user`. Revisar que no se retengan datos para entrenamiento |
| Auditoría | **Data Access audit logs** activos para GCS, BigQuery, DLP y KMS. Exclusión de payloads en los logs de la aplicación (registrar `doc_id`, nunca texto ni NSS). Sink de auditoría con retención definida. ✅ **Implementado (2026-12-21):** Storage, KMS y DLP con `ADMIN_READ`, `DATA_READ` y `DATA_WRITE` (BigQuery los registra siempre). En lugar de un sink, el bucket `_Default` conserva los registros 365 días en prod y 30 en dev. Cuatro alertas por correo: llave de cuenta de servicio creada, cambio de permisos, versión de llave KMS desactivada o destruida, y lectura de un PDF del bucket raw por alguien distinto de `sa-etl` |
| CI/CD | Workload Identity Federation. `gitleaks` y `detect-secrets` en pre-commit. Dependabot o Renovate. Revisión de Terraform (`tflint`, `checkov`). ✅ `terraform fmt`, `validate` (prod y dev), `tflint` y `checkov` corren en pre-commit desde el 2026-12-21; las reglas omitidas llevan su motivo junto al recurso. WIF se configura en el paso 3, junto con el primer flujo de CI. ✅ **Implementado (2026-12-30):** GitHub Actions con `pytest` (cobertura mínima de 90 %) y todos los hooks; acciones y hooks fijados por SHA; `actionlint` y `zizmor`; Dependabot mensual con 7 días de espera. WIF directo (sin cuenta de servicio): pool `github` cuya condición exige el ID numérico del repositorio y de su dueño, y en prod además `refs/heads/main`; los workflows solo tienen `artifactregistry.writer` sobre el repositorio `ehr`. El CI no corre mientras el budget de Actions de la cuenta de GitHub esté en $0 sin método de pago; mientras tanto, `pre-commit` local es el control |
| Laptop / GitHub | Ver 6.5 |

### 6.3 Cuentas de servicio (mínimo privilegio)

| Cuenta | Permisos |
|---|---|
| `sa-uploader` (o grupo humano `ehr-uploaders`) | `storage.objectCreator` sobre el bucket raw. **Sin lectura** |
| `sa-etl` (Cloud Run) | `storage.objectViewer` sobre raw · `dlp.user` · `cloudkms.cryptoKeyDecrypter` sobre la llave de seudonimización · `bigquery.dataEditor` sobre `ehr_stg` y `ehr_ops` · `bigquery.jobUser` |
| `sa-pubsub-push` | `run.invoker` sobre `ehr-etl` |
| `sa-sql-runner` | `bigquery.dataEditor` sobre `ehr_core` y `ehr_vector` · `bigquery.dataViewer` sobre `ehr_stg` · `bigquery.connectionUser` |
| Conexión BQ → Vertex | `aiplatform.user` |
| Grupo `ehr-study-members` (solo integrantes del estudio) | `bigquery.dataViewer` sobre `ehr_core` y `ehr_vector` · `bigquery.jobUser`. **Sin acceso al bucket raw** |
| Subgrupo `ehr-data-stewards` (responsable del estudio, 1-2 personas, dentro de `ehr-study-members`) | Lectura del bucket raw solo para auditoría o reproceso, con acceso registrado en los Data Access audit logs |

✅ **Creadas en el paso 2 (2026-12-21), en prod y en dev:** `sa-uploader`, `sa-etl` y `sa-sql-runner`. Los permisos de BigQuery se dan como accesos por dataset (`WRITER` y `READER`, equivalentes a `dataEditor` y `dataViewer`) y solo `sa-etl` puede leer el bucket raw. Se agregan cuando se usen: `sa-pubsub-push` (paso 7), `dlp.user` y la llave de seudonimización (paso 5), `connectionUser` y `aiplatform.user` (paso 8). Terraform corre como `sa-terraform`, que solo puede otorgar `bigquery.jobUser`, `dlp.user` y `aiplatform.user` (ver [RB-002](docs/runbooks/RB-002-arranque-proyecto-gcp.md)).

### 6.4 Organización `udg.mx`: políticas heredadas y controles propios

El proyecto vive dentro de la organización de la Universidad de Guadalajara. Eso trae ventajas (políticas de organización y grupos de Workspace) y tres implicaciones que hay que atender:

1. **Políticas heredadas.** TI de la UdeG define las políticas de organización. Lo normal es que no tengamos `orgpolicy.policyAdmin`, así que en el paso 0 se **revisan las políticas efectivas** del proyecto (consola: *IAM y administración → Políticas de la organización*) y se decide para cada una:

| Control deseado | Si la organización ya lo aplica | Si no lo aplica (o no lo sabemos) |
|---|---|---|
| `iam.disableServiceAccountKeyCreation` | Nada que hacer | Nadie recibe `iam.serviceAccountKeyAdmin`. Alerta por log de auditoría si se crea una llave (`CreateServiceAccountKey`). CI con Workload Identity Federation |
| `storage.publicAccessPrevention` y `storage.uniformBucketLevelAccess` | Nada que hacer | Se fijan **por bucket** en Terraform y se validan con `checkov` en CI |
| `gcp.resourceLocations` | Verificar que permita `us-central1` | Variable de región única en Terraform, aserción en CI y revisión mensual con Cloud Asset Inventory |
| `iam.allowedPolicyMemberDomains` | Si restringe a `udg.mx`, **solo cuentas de la UdeG** pueden recibir permisos. Los integrantes externos (por ejemplo, médicos del IMSS) necesitarían una cuenta UdeG o una excepción de TI | Acceso humano solo vía grupo, con alerta ante cualquier `SetIamPolicy` y revisión trimestral |
| Políticas que **bloqueen** algo del plan (por ejemplo restricción de servicios, de Cloud Run público o de CMEK) | Pedir una excepción a TI de la UdeG para el proyecto o adaptar el diseño. Cloud Run ya es privado por diseño | — |

   **Resultado de la revisión (2026-12-12):** `udg.mx` **no aplica ninguna** de las políticas relevantes en este proyecto. `gcloud org-policies list` devuelve 0 políticas propias, y las efectivas son: `iam.allowedPolicyMemberDomains` = `allowAll`, `gcp.resourceLocations` = `allowAll` e `iam.disableServiceAccountKeyCreation` = `enforce: false`. El único principal del proyecto es la cuenta del alumno con `roles/owner`. Consecuencias:
   * Se aplican **todos los controles de la columna "Si no lo aplica"**. El rol `owner` de proyecto no incluye `orgpolicy.policyAdmin`, así que no podemos fijar políticas de organización nosotros mismos. Opcionalmente se le puede pedir a TI de la UdeG que las fije a nivel de proyecto.
   * Sí se pueden agregar integrantes externos a la UdeG (por ejemplo, médicos del IMSS). Por eso mismo es indispensable la alerta ante cambios de IAM.
   * Hay un **solo Owner**, lo que es un punto único de falla. Agregar el Owner de respaldo es prioritario.
   * ✅ **Owner de respaldo agregado y aceptado (2026-12-12).** **Owner de respaldo:** la cuenta personal de Gmail del propio alumno, para que el proyecto no dependa del ciclo de vida de la cuenta `@alumnos.udg.mx`. GCP rechaza agregarla por API (`ORG_MUST_INVITE_EXTERNAL_OWNERS`): un Owner externo a la organización **solo se agrega por invitación desde la consola** y tiene que aceptarla por correo. Es una cuenta de emergencia, no de uso diario, y requiere verificación en dos pasos. A futuro conviene un segundo Owner que sea otra persona (por ejemplo, el director de tesis), para no depender de una sola persona.
   * **Permisos heredados de la organización:** `get-ancestors-iam-policy` responde *"User is not permitted to access IAM policy for one or more of the ancestors"*. No podemos ver qué roles tienen los administradores de `udg.mx` sobre el proyecto, así que queda como **riesgo residual** en ADR-000, mitigado con CMEK, Data Access audit logs y alertas de IAM.

2. **Grupo de acceso.** Se crea `ehr-study-members@udg.mx` (o en groups.google.com si el Workspace de alumnos no permite crear grupos), con unión **solo por invitación**, miembros ocultos y el responsable del estudio como único administrador.

3. **Riesgos propios de una organización ajena al estudio** (se registran en ADR-000):
   * **Administradores de la organización.** Los super administradores de UdeG pueden heredar o concederse acceso. Se mitiga con CMEK (llave en el proyecto), Data Access audit logs y alertas de IAM. Si el protocolo exige excluirlos de forma estricta, habría que mover el proyecto a otra organización.
   * **Ciclo de vida de la cuenta de alumno.** Si `@alumnos.udg.mx` se suspende al egresar, el proyecto puede quedar sin dueño o borrarse. Se mitiga con un segundo `Owner` con cuenta institucional estable (por ejemplo, el director de tesis), o **transfiriendo la propiedad del proyecto** a una cuenta de académico.
   * **VPC Service Controls** existe en la organización, pero requiere permisos a nivel de organización. Queda fuera de alcance y se compensa con IAM mínimo, CMEK, Cloud Run privado y auditoría.

### 6.5 Higiene de lo que ya existe (antes de subir nada)

**Resultado del inventario (2026-12-12):**

| Ubicación | Qué contiene | Nivel de riesgo |
|---|---|---|
| GitHub `SanehetSiordia/AI_EHR_MX` (**público**; ramas `main`, `PDFrecopilation`, `DTanalysis`, `NLPanalysis`, `SQLtoCSV`) | Código, el esquema SQL **sin datos** (los INSERT están vacíos), el catálogo CIE-10 y 6 CSV de `DTanalysis/Data` con una fila por paciente: edad, género, signos vitales y laboratorios, **sin NSS ni fechas**. Se revisó todo el historial de commits y nunca se subieron PDF, pickles ni texto clínico | Bajo: datos ya anonimizados. Hay que confirmar que el protocolo permite publicarlos; si no, se borran de la rama |
| `0-ULTIMOS_PDFS/` (201 MB, 976 PDF), `clinicalData_recopilation/DatosClinicos/` (20 PDF), `Expedientes Ejemplos/` (8 PDF) | Expedientes completos con nombre, NSS y texto clínico. **984 archivos tienen el NSS en el nombre** | **Alto** |
| `*/PickleFiles/*.pickle` (17), `clinicalData_recopilation/TextFiles/*.txt` (19) | Diccionarios extraídos y texto crudo de los PDF | **Alto** |
| `clinicalData_analysis/Archivos_CSV/`, `MySQL_Extraction/Archivos_CSV/` (18 CSV), `DFGeneral.csv`, `LabsPreprocesados.csv` | Notas, embeddings y laboratorios con el NSS como índice | **Alto** |
| `Esquemas/` (volcado de MySQL **con datos**) | Toda la base de la tesis | **Alto**. Además, es la referencia para la prueba de paridad del paso 4 |
| `Reportes/` (`NSS faltantes.xlsx`, `Reporte1.xlsx`, `laba fallas.txt`), `0-ResumenRegistro/Registro.csv`, xlsx de `MODELADO BD` | Listas de NSS y ejemplos con NSS | **Alto** |
| `ResultsText/`, `Txt_Result/`, `Graficas/`, `Resultados/` | Métricas y gráficas de los modelos | Bajo |

**Medidas para el disco local** (Windows 11 Home no incluye BitLocker para unidades de datos):
* Mover todo lo de riesgo alto a un **contenedor cifrado de VeraCrypt** fuera de la carpeta del repositorio (por ejemplo, `D:\Documentos\0-TESIS\_datos_cifrados\`). Se monta solo cuando haga falta: pruebas de paridad (paso 4) y carga histórica (paso 7).
* El repositorio nuevo vive **en otra carpeta**: `D:\Repositories\proyecto_gcp_refactorizacion_tesis\` ([GitHub](https://github.com/SanehetSiordia/proyecto_gcp_refactorizacion_tesis)), nunca dentro de `programa_python\`.
* No sincronizar la carpeta de datos con Google Drive for desktop ni con OneDrive. ✅ Verificado el 2026-12-12: `D:\\Documentos\\0-TESIS\\` no se sincroniza con ninguno de los dos. Hay que mantenerlo así cuando se cree el contenedor cifrado.

1. **Inventariar los datos personales locales:**
   * `0-ULTIMOS_PDFS/`, `Expedientes Ejemplos/`, `clinicalData_recopilation/DatosClinicos/`
   * `*.pickle`, `*.csv` (contienen el NSS como índice), `TextFiles/*.txt` (texto crudo de PDF)
   * `Registro.csv`, el dump `Esquemas/*.sql`, el xlsx de `MODELADO BD`
2. **Revisar las ramas públicas de GitHub** `PDFrecopilation`, `DTanalysis` y `NLPanalysis` por si tienen esos archivos. Si los tienen: volver privado el repositorio, purgar el historial (por ejemplo con `git filter-repo`) y evaluar con el comité si hubo una exposición.
3. El repositorio nuevo `proyecto_gcp_refactorizacion_tesis` arranca **limpio** (hoy solo tiene `README.md` y `diagrama.png`, sin `.gitignore`; **privado** desde el 2026-12-12, ver D7), con `.gitignore` que bloquea `*.pdf`, `*.pickle`, `*.csv`, `*.sql` con datos, `data/` y `TextFiles/`. Solo entran fixtures sintéticos.
4. Después de la carga a GCP y de validarla, cifrar o retirar las copias locales según lo que indique el protocolo.

---

## 7. Optimización de costos

| Palanca | Medida |
|---|---|
| Sin nada encendido | Cloud Run con `min-instances=0` y `max-instances` limitado (por ejemplo 3); job de carga histórica bajo demanda. Sin endpoints de Vertex ni índice vectorial en esta fase |
| Capas gratuitas | El volumen (unos 1,000 PDF de ~25 KB, es decir ~25 MB) cabe en la capa gratuita de Cloud Run, Pub/Sub y BigQuery (almacenamiento y consultas) |
| Almacenamiento | Coldline para los PDF. Respetar el mínimo de 90 días (no reemplazar objetos) y no re-leer los PDF para re-vectorizar: los embeddings se regeneran desde BigQuery |
| BigQuery | Precio on-demand. `maximum_bytes_billed` en el runner. Clustering por `patient_id`. Evitar `SELECT *` en las vistas. Expiración de tablas en `dev` |
| Embeddings | Se generan **una sola vez por chunk y versión de modelo** (procesamiento incremental: solo chunks sin embedding). Del orden de unos pocos millones de caracteres en total, es decir, centavos de dólar |
| DLP | Inspeccionar solo los campos de texto libre, no el PDF completo. El volumen es de MB, así que el costo es marginal |
| Logs | Nivel INFO, sin payloads. Exclusión de logs ruidosos (por ejemplo health checks) y retención por defecto de 30 días |
| KMS | 1-2 llaves; su costo mensual es mínimo. No rotar más seguido de lo que exige la política |
| Gobierno de costos | **Budget con alertas** al 50/90/100 % (por ejemplo, MX$200 al mes en esta fase). Etiquetas `env`, `fase` y `componente` en todos los recursos. Export de facturación a BigQuery (opcional) |

### 7.1 Facturación: Free Trial

* Estado al 2026-12-12: **crédito de bienvenida de MX$5,344**, del que quedan **MX$4,971**. **Vence el 23 de enero de 2027** (41 días).
* Ya se consumieron unos MX$373. Antes del paso 2 hay que revisar en *Facturación → Informes* qué servicio y qué proyecto los gastó, y apagar lo que no sea de este plan.
* Al vencer el Free Trial **se detienen todos los recursos** y, si no se actualiza a cuenta de pago, se pueden eliminar después de un periodo de gracia. Ni el bucket con los PDF ni BigQuery deben depender de que el trial siga activo.
* **Recomendación:** hacer *Upgrade* a cuenta de pago antes del paso 7 (primera carga de datos reales), con el budget y las alertas ya activos. Al actualizar, el crédito restante se conserva hasta su fecha de vencimiento.
* **Cuenta de facturación identificada** (2026-12-12). Su ID **no se escribe en el repositorio**: va en `infra/terraform/envs/*/terraform.tfvars`, que está en `.gitignore`, o en la variable de entorno `TF_VAR_billing_account`.
* **Origen del gasto previo** (reportes de sep-dic 2026, MX$376.30): **nada salió de `tesis-dbvector-llms`**. Todo vino de otros dos proyectos ligados a la misma cuenta de facturación: `applied-primacy-512618-h7` ("My First Project", MX$202: Compute Engine, Cloud SQL, Redis) y `prueba-vps-vpg-contafiscal` (MX$174: Compute Engine, Secret Manager, KMS). ✅ **Ambos proyectos se eliminaron desde la consola el 2026-12-12.** Quedan en "pendientes de eliminación" 30 días y después se borran por completo. Ya no generan cargos nuevos. En la cuenta solo queda `tesis-dbvector-llms` (el 2026-12-21 se agregó `tesis-dbvector-llms-dev`).
* ✅ **Budget de cuenta creado el 2026-12-12:** `ehr-fases-1-4`, MX$200 al mes, alertas al 50/90/100 % del gasto real, `EXCLUDE_ALL_CREDITS`, sin filtro de proyecto (cubre toda la cuenta). Las alertas llegan por correo a los administradores de la facturación. ✅ Importado a Terraform en el paso 2.4.
* **Dos budgets:** uno sobre **toda la cuenta de facturación** (detecta gasto de cualquier proyecto) y otro filtrado a los proyectos de la tesis. ⏸️ **El segundo se difiere (2026-12-21):** mientras la cuenta solo tenga los proyectos de la tesis, mediría lo mismo que el de cuenta. Se crea si se agrega otro proyecto a la cuenta.
* **Budget durante el trial:** se crea con `credit-types-treatment = EXCLUDE_ALL_CREDITS`, para que mida el **costo bruto**. Si incluyera los créditos, el costo neto sería MX$0 y las alertas nunca se dispararían. Se crea desde el paso 0, con `gcloud`, porque ya hay consumo, y en el paso 2 se importa a Terraform.
* El crédito alcanza de sobra para las fases 1 a 4 (el costo estimado es de unos cuantos dólares al mes). Las limitaciones del trial (por ejemplo, sin GPU) solo afectan a la fase 5.
| Ambientes | ✅ **Corregido el 2026-12-21:** `dev` **permanente**, igual a prod con CMEK y solo datos sintéticos, con plazos cortos para limpiar: retención de 1 día en el bucket raw, tablas de BigQuery que caducan a los 7 días y registros de 30 días. No se destruye porque los llaveros de KMS no se pueden borrar y los recursos vacíos casi no cuestan (unos US$0.12 al mes por las dos llaves) |

> Estimación de esta fase: **menos de US$5 al mes** en operación normal. Hay que validarla con la calculadora de precios y con el export de facturación cuando todo esté desplegado.

---

## 8. Reproducibilidad, calidad y operación

* **Entorno:**
  * Python 3.13, con dependencias fijadas en `uv.lock` (`uv` ≥ 0.13).
  * Imagen Docker con digest fijo.
  * pdfminer.six y pdfplumber en versiones actuales: hay que validar que las regex sigan funcionando, porque el espaciado del texto cambia entre versiones.
* **Infraestructura:** todo en Terraform. Un `make plan` / `make apply` por ambiente.
* **Versionado:**
  * Cada parser, plantilla DLP, catálogo CIE-10 y modelo de embeddings tiene su versión.
  * Esa versión se guarda en cada fila (linaje).
  * Reprocesar es determinístico: mismo PDF y mismas versiones producen las mismas filas, gracias al `MERGE` por llaves.
* **Pruebas:**
  * Pruebas unitarias por parser con texto sintético.
  * **Prueba de paridad** contra el dump de MySQL: conteos por tabla y una muestra campo a campo. Se ejecuta en local, sin subir el dump.
  * Pruebas de integración con fakes.
  * Pruebas SQL de las vistas.
* **Calidad de datos** (`sql/quality/`, o Dataplex Data Quality más adelante):
  * Unicidad de llaves y no nulos en las llaves.
  * Rangos fisiológicos (temperatura 30-45 °C, SpO₂ 0-100, etc.).
  * Laboratorio a ≤7 días del ingreso.
  * Correlaciones esperadas (urea vs urea calculada ≈ 1; Hb vs Hto y TP vs INR ≈ 0.96).
  * % de faltantes por determinación contra lo reportado en la tesis (~44-50 % de variables con más de 60-65 % de faltantes).
  * Distribución de etiquetas contra 61 / 73 / 39.
  * **Cero coincidencias** de patrones de NSS o CURP en `ehr_core` y `ehr_vector`: prueba de fuga de datos personales.
* **Observabilidad:**
  * Logs estructurados con `run_id` y `doc_id`.
  * Métricas basadas en logs (documentos OK, duplicados y en cuarentena).
  * Alertas de Cloud Monitoring: mensajes en la DLQ > 0, errores 5xx de Cloud Run y presupuesto.
* **Documentación:**
  * ADR por cada decisión de la sección 3 y 10.
  * Diccionario de datos generado desde los esquemas.
  * Runbooks: carga histórica, reproceso y rotación de llaves.

---

## 9. Hoja de ruta paso a paso

Cada paso termina con una **revisión conjunta**: tú me compartes el código o la salida y yo reviso la arquitectura, la seguridad y el costo antes de avanzar.

| Paso | Objetivo | Entregables | Criterio de terminado |
|---|---|---|---|
| **0. Prerrequisitos y gobierno** | Fijar lo ético y lo legal y las decisiones D1 a D6 | ✅ Autorización del protocolo para usar la nube (acceso privado, sin residencia en México). ✅ Región `us-central1`. ✅ Proyecto `tesis-dbvector-llms` en la organización `udg.mx`, con Free Trial activo. ✅ Políticas heredadas revisadas: ninguna aplica (6.4). ✅ Gasto previo identificado y proyectos ajenos eliminados (7.1). ✅ Budget de cuenta creado. ✅ Owner de respaldo (Gmail del alumno). ✅ Sin instancias de Cloud SQL. ⏸️ Grupo `ehr-study-members` diferido (no hay otros integrantes en GCP por ahora). 📝 Borrador de [ADR-000](docs/adr/ADR-000-gobierno-cuenta-region-facturacion.md). ✅ Verificación en dos pasos en ambas cuentas. ✅ Referencia del dictamen (Ref. 09-B5-61-2800/202100/). ✅ Re-aprobación posterior a 2022 confirmada (copia del dictamen pendiente de archivar). ✅ [ADR-000](docs/adr/ADR-000-gobierno-cuenta-region-facturacion.md) aceptado. **Paso 0 cerrado (2026-12-12)** | Constancia de la autorización archivada. Políticas heredadas documentadas. ADR-000 registrado |
| **1. Higiene y repositorio nuevo** | Que ningún dato personal llegue a git ni a la nube sin control | Inventario de datos personales (6.5). Revisión de GitHub. Repositorio `proyecto_gcp_refactorizacion_tesis` con la estructura 5.2, pre-commit (`ruff`, `mypy`, `gitleaks`) y `.gitignore` estricto | `gitleaks` limpio. Ningún archivo con datos reales en git ✅ **Paso 1 completado (2026-12-13):** inventario (6.5); GitHub de la tesis revisado sin datos personales; repositorio privado con `.gitignore`, `.gitattributes` (LF) y pre-commit (`gitleaks`, `no-nss`, `ruff`, `mypy`); estructura de carpetas, plan, ADR-000 y diagrama en `feature-inicio`; 1,101 archivos sensibles (≈275 MB) migrados a un contenedor VeraCrypt con respaldo verificado por SHA-256 en USB, originales borrados y espacio libre sobrescrito con `cipher /w` (runbook RB-001, que se guarda **fuera del repositorio** porque describe rutas y ubicaciones de los datos locales). Pendiente: PR de `feature-inicio` a `main` |
| **2. Fundación GCP (Terraform)** | Base segura y barata | Proyecto prod (`tesis-dbvector-llms`, ya existe: se importa a Terraform) y proyecto dev, APIs, budget, KMS, bucket Coldline, datasets vacíos, cuentas de servicio con IAM, audit logs, **controles de 6.4** que la organización no cubra. Artifact Registry y WIF pasan al paso 3 | `terraform plan` sin diferencias. Revisión IAM y CIS básica. Budget activo. Controles de 6.4 verificados ✅ **Paso 2 completado (2026-12-21)** en la rama `feature-base-gcp-terraform`: arranque sin llaves con `sa-terraform` impersonada ([RB-002](docs/runbooks/RB-002-arranque-proyecto-gcp.md)); estado en GCS por ambiente; budget importado; llaves CMEK `raw` y `bigquery` con rotación de 90 días; bucket raw Coldline con versiones y retención; 4 datasets con accesos por cuenta; 3 cuentas del pipeline; audit logs y 4 alertas por correo (la de cambio de permisos, probada de principio a fin); `fmt`, `validate`, `tflint` y `checkov` en pre-commit; módulo `fundacion` común y `dev` permanente. `terraform plan` sin diferencias en prod y dev. Pendiente: PR a `main` |
| **3. Paquete base y dominio** | Esqueleto orientado a objetos y testeable | `config`, `domain`, `observability`, interfaces (puertos) y fakes. Primeras pruebas. Artifact Registry (con escaneo de vulnerabilidades) y Workload Identity Federation para GitHub Actions, movidos del paso 2 | `pytest` en verde. `mypy --strict` en `domain` ✅ **Paso 3 completado (2026-12-30)** en la rama `feature-paso3-paquete-base`: paquete `ehr-pipeline` con `uv`, Python 3.13 y `mypy --strict` en todo `src`; `Settings` por ambiente; logs JSON con lista de campos permitidos y redacción de NSS, CURP y correo; dominio inmutable con tipos `RawDocumento` y `DocumentoAnonimizado` separados; puertos de extracción, persistencia y anonimización con sus fakes; `Deidentifier` concreto; 71 pruebas con 100 % de cobertura. CI en GitHub Actions (6.2). Artifact Registry `ehr` en prod y dev (etiquetas inmutables, limpieza automática y escaneo de vulnerabilidades solo en prod) y WIF para GitHub Actions; `terraform plan` sin diferencias en los dos ambientes. Pendiente: PR a `main` |
| **4. Extracción y clasificación** | Portar la lógica de la tesis a clases | `PdfTextExtractor`, `DocumentClassifier`, los 4 parsers (incluido **interconsulta**, nuevo), `Cie10Catalog` (recuperar o reconstruir H2) y el CLI `validate` para la prueba de paridad local | Paridad con el dump de MySQL (conteos por tabla y una muestra de campos ≥ 98 %, con las diferencias explicadas). Conteo de cohorte conciliado (H6) |
| **5. Anonimización** | Garantizar que solo salgan datos anonimizados | Plantillas DLP (JSON + Terraform), `Pseudonymizer` con KMS, desplazamiento de fechas por paciente, separación de tipos `Raw` / `Deidentified` | Prueba de fuga: 0 coincidencias de NSS, CURP o nombres en una muestra revisada a mano. Intervalos entre fechas conservados |
| **6. Esquema y carga a BigQuery** | Tablas estructuradas en BigQuery | DDL de `ehr_ops`, `ehr_stg`, `ehr_core` y `ehr_vector`. `LabValueNormalizer` y `cat_determinacion`. MERGE de stg a core. Vistas `v_cohorte` y `v_labs_wide`. Runner SQL | Aserciones de calidad en verde. `v_labs_wide` reproduce la matriz de la tesis (alrededor de 91 columnas) |
| **7. Ingesta por eventos y carga histórica** | Automatizar el flujo 1→3 | Dockerfile. Cloud Run service con push autenticado. Notificación GCS → Pub/Sub + DLQ. Registro de ingesta (idempotencia). Cloud Run Job de carga histórica. Cargar los 976 PDF con nombres opacos | Cada PDF termina en OK, DUPLICADO o CUARENTENA, sin pérdidas. Reprocesar no duplica filas |
| **8. Vectorización** | Tabla vectorial lista para la fase 5 y para el RAG | `SectionChunker` / SQL de chunking. Conexión BQ → Vertex. Modelo remoto. Vectorización incremental. Comparativo pequeño de los 2 modelos de embeddings (D2). Smoke test de `VECTOR_SEARCH` que respeta `uso_permitido` | 100 % de los chunks con embedding de la dimensión esperada. Consulta de vecinos con resultados coherentes |
| **9. Gobierno, monitoreo y cierre** | Dejar la fase operable | Policy tags en Dataplex. Alertas. Dashboard de ingesta (opcional en Looker Studio). Runbooks. Diccionario de datos. Retiro o cifrado de las copias locales | Checklist de seguridad (6.2) cubierto. Costo real dentro del budget. Visto bueno para iniciar la fase 5 |

Orden sugerido de dependencias: 0 → 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9.

* Los pasos 3 a 6 se desarrollan **en local con datos sintéticos** y se prueban con los PDF reales solo en la laptop autorizada.
* La primera vez que un dato real llega a GCP es en el paso 7, ya con anonimización.

---

## 10. Decisiones pendientes y riesgos

### 10.1 Decisiones (se resuelven en el paso 0 u 8)

| ID | Pregunta | Opciones | Recomendación inicial |
|---|---|---|---|
| D1 | Región | `us-central1` | ✅ **Cerrada (2026-12-12): `us-central1`.** El protocolo no exige residencia en México. Es una región de bajas emisiones de CO₂, del nivel de precios más bajo y con todos los servicios. Alternativa equivalente si un servicio no estuviera disponible: `us-west1` (Oregon, también de bajas emisiones) |
| D6 | Tipo de cuenta | Cuenta personal contra organización | ✅ **Cerrada (2026-12-12): cuenta institucional en la organización `udg.mx`**, proyecto `tesis-dbvector-llms`. Se aplican las políticas heredadas y se complementan con los controles de 6.4 |
| D7 | Visibilidad del repositorio `proyecto_gcp_refactorizacion_tesis` | Privado / público | ✅ **Cerrada (2026-12-12): privado.** Pasará a público al terminar, cuando se haya revisado el historial completo (por ejemplo, con `gitleaks detect` sobre todos los commits) y se confirme que no tiene datos personales ni secretos |
| D2 | Modelo de embeddings | `text-multilingual-embedding-002` contra `gemini-embedding-001` | Decidir con una prueba pequeña de recuperación en el paso 8 |
| D3 | Si se usa la interconsulta como entrada de los modelos | Sí, si su fecha es anterior al egreso / No | Guardarla siempre. Para el modelado, solo si su fecha es ≤ la del primer laboratorio o de las primeras 48 h |
| D4 | Desplazamiento de fechas contra conservar las fechas reales | Desplazar / conservar solo intervalos | Desplazar (conserva los intervalos y reduce la reidentificación) |
| D5 | Orquestar el SQL con Dataform ahora o en la fase de Workflows | Ahora / después | Después: un runner simple basta hasta la fase 5 |

### 10.2 Riesgos

| Riesgo | Mitigación |
|---|---|
| Acceso de personas ajenas al estudio (condición del protocolo) | Solo el grupo `ehr-study-members` tiene acceso. Alertas ante cambios de IAM y revisión trimestral de IAM y audit logs. Los administradores de la organización `udg.mx` se tratan como riesgo residual documentado (6.4) |
| Suspensión o compromiso de la cuenta de alumno dueña del proyecto | Verificación en dos pasos. Segundo Owner con cuenta institucional estable o transferencia de la propiedad del proyecto a un académico. Códigos de recuperación guardados fuera de línea |
| Vence el Free Trial (23 de enero de 2027) y se detienen los recursos | Upgrade a cuenta de pago antes del paso 7, con budget y alertas activos (7.1) |
| Una política heredada de `udg.mx` bloquea un servicio o un integrante externo | Revisar las políticas en el paso 0 y pedir una excepción a TI de la UdeG con anticipación |
| Las regex fallan con versiones nuevas de pdfminer o pdfplumber, o con plantillas posteriores a 2022 | Prueba de paridad, cuarentena y versionado de parsers |
| Reidentificación por cuasi-identificadores en una cohorte pequeña (173) | Policy tags, acceso restringido, desplazamiento de fechas y edad en rangos para las vistas de exploración |
| Falta el catálogo CIE-10 (H2) | Reconstruirlo desde las etiquetas del dump y validarlo con los médicos colaboradores |
| Conteos de cohorte inconsistentes (H6) | Conciliarlos en el paso 4 y documentar la versión oficial de la cohorte |
| Costos inesperados (reintentos en bucle, consultas grandes) | DLQ con `max_delivery_attempts`, `max-instances`, `maximum_bytes_billed` y budget con alertas |

---

## 11. Anexo: correspondencia del código actual con los módulos nuevos

| Código actual | Módulo o clase nueva | Cambio principal |
|---|---|---|
| `main.py` (menú con `input()`) | `entrypoints/http_app`, `entrypoints/cli` | Sin interacción; manejado por eventos o por argumentos |
| `PDFSupports.rutasCarpetas()` | `config` + `GcsBlobReader` | Sin rutas locales |
| `PDFSupports.codesCIE10()` | `labeling.Cie10Catalog` + `ehr_core.cat_cie10` | Catálogo versionado en lugar de un txt perdido |
| `PDFSupports.estructuraNotaInicial/NotaFinal/Laboratorio()` | `parsing/patterns/*` | Regex declarativas por plantilla y versionadas |
| `PDFSupports.setDict*()` | `domain.*` | Diccionarios sustituidos por modelos tipados |
| `PDFSupports.pickleGuardar/CargarDic()` | `persistence.Repository` | Se eliminan los pickles |
| `PDFWorks.pdfsOrganizar()` | `classification.DocumentClassifier` | No renombra ni mueve archivos; el tipo queda como metadato |
| `PDFWorks.extraccionPDFNotaInicial()` | `parsing.IngresoParser` | Sin escribir `.txt` de depuración con datos personales |
| `PDFWorks.extraccionPDFNotaFinal()` | `parsing.EgresoParser` + `labeling.LabelResolver` | La etiqueta queda separada del parseo |
| `PDFWorks.extraccionPDFLaboratorio()` | `parsing.LaboratorioParser` + `normalization.LabValueNormalizer` | Valores normalizados y catálogo |
| *(no existía)* | `parsing.InterconsultaParser` | Nuevo |
| `SQLconnect.*` (MySQL) | `persistence.BigQueryRepository` + `sql/transform` | IAM en lugar de contraseñas; MERGE idempotente |
| `clinicalData_analysis/sql_connection.recolectar_datos/labs` | Vistas `v_cohorte`, `v_labs_wide` | Sin usar la evolución del egreso como entrada (H3) |
| `word_embedding_fasttext.clean_text_*` | `normalization.TextNormalizer` + `SectionChunker` | Sin stopwords ni stemming; embeddings de Vertex |
| `MySQL_Extraction/*`, CSV | Vistas de BigQuery | Se eliminan los CSV intermedios |

---

*Siguiente acción:* cerrar lo que falta del **Paso 0** (políticas heredadas de `udg.mx`, gasto ya consumido del trial, verificación en dos pasos, grupo con los integrantes, Owner de respaldo y ADR-000) y empezar el **Paso 1** (higiene y repositorio nuevo).
