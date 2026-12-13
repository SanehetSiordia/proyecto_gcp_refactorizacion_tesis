# ADR-000: Gobierno del proyecto en GCP (autorización, cuenta, región, acceso y facturación)

| Campo | Valor |
|---|---|
| Estado | **Aceptado** (2026-12-12) |
| Fecha | 2026-12-12 |
| Fase | Paso 0, prerrequisitos y gobierno ([README_PLAN.md](../../README_PLAN.md), sección 9) |
| Decisiones cubiertas | D1 (región) y D6 (tipo de cuenta) de la sección 10.1, más acceso, facturación y riesgos residuales |
| Reemplaza a | — |

> Este documento se versionará en git. **No contiene** correos, IDs de facturación ni datos personales; esos valores viven en `terraform.tfvars` (excluido de git) o en la consola de GCP.

---

## 1. Contexto

* La tesis *"Diagnóstico Clínico Automático de Enfermedades Respiratorias a partir del Expediente Clínico Electrónico"* (UdeG, 2022) trabajó con expedientes reales del CMNO-IMSS en una laptop, con MySQL local y sin control de accesos.
* La migración a GCP (fases 1 a 4) guardará los PDF originales, que contienen datos identificables, en Cloud Storage, y los datos anonimizados en BigQuery.
* Para eso hay que dejar asentado:
  1. si el protocolo de ética permite la nube;
  2. en qué cuenta, organización y región vivirán los datos;
  3. quién tiene acceso;
  4. cómo se controla el costo;
  5. qué riesgos quedan sin mitigar del todo.

---

## 2. Decisiones

### 2.1 Autorización ética

* El protocolo **IMSS R-2021-785-035** permite guardar y procesar los expedientes en la nube, con la condición de que el acceso sea **privado y exclusivo para los integrantes del estudio**.
* El protocolo **no exige** que los datos permanezcan en México.
* **Constancia:** Dictamen de Aprobación del Comité Nacional de Investigación Científica del IMSS, del 21 de abril de 2021, **Ref. 09-B5-61-2800/202100/** (formato F-CNIC-2020-324), registro **R-2021-785-035**. Está dirigido al investigador responsable de la División de Cardio-Neumología del HE CMNO. El documento se archiva fuera del repositorio.
* **Vigencia:** el dictamen original tenía vigencia de un año. El responsable del estudio confirma que **hubo re-aprobación después de 2022** y que la autorización vigente cubre el almacenamiento en la nube con acceso privado.
* *Seguimiento (no bloqueante):* archivar la copia del dictamen de re-aprobación cuando esté disponible y anotar aquí su referencia. Mantener al día los informes de enero y julio al Comité.
* *Acción pendiente:* aclarar en la documentación del estudio la discrepancia entre la tesis, que invoca la exención de consentimiento, y el artículo MDPI, que menciona consentimiento informado.

### 2.2 Cuenta y organización (D6)

* El proyecto **`tesis-dbvector-llms`** pertenece a la organización **`udg.mx`** y su dueño principal es la cuenta institucional del alumno.
* Se usa como **proyecto de producción** (datos reales).
* En el paso 2 se crea un proyecto separado `tesis-dbvector-llms-dev`, solo con datos sintéticos.

### 2.3 Región (D1)

* **`us-central1` (Iowa)** para todos los recursos:
  * Cloud Storage, Pub/Sub, Cloud Run, Sensitive Data Protection, Cloud KMS y Artifact Registry;
  * BigQuery con datasets **regionales** (no la multirregión `US`);
  * la conexión de BigQuery con Vertex AI.
* Motivos:
  * Google la clasifica como región de **bajas emisiones de CO₂**.
  * Está en el nivel de precios más bajo.
  * Tiene todos los servicios y modelos que requiere el plan.
  * Usar una sola región evita costos de salida de datos.
* Alternativa si un servicio no estuviera disponible: `us-west1` (Oregon), también de bajas emisiones.

### 2.4 Acceso

| Principal | Rol | Uso |
|---|---|---|
| Cuenta institucional del alumno | `roles/owner` | Uso diario |
| Cuenta personal de Gmail del alumno | `roles/owner` | **Solo emergencias.** Evita que el proyecto dependa del ciclo de vida de la cuenta de alumno. Se agregó por invitación desde la consola, porque GCP exige invitación para un Owner externo a la organización (`ORG_MUST_INVITE_EXTERNAL_OWNERS`) |
| Grupo `ehr-study-members` | Lectura de `ehr_core` y `ehr_vector` | **Diferido.** Hoy no hay más integrantes que usen GCP. Se crea cuando se incorpore el primero, y desde entonces el acceso humano a los datos se da solo por el grupo |
| Cuentas de servicio del pipeline | Mínimo privilegio ([README_PLAN.md](../../README_PLAN.md), sección 6.3) | Se crean en el paso 2 |

* ✅ Las dos cuentas Owner tienen **verificación en dos pasos** activa (revisado el 2026-12-12). La cuenta institucional usa llaves de acceso y app de autenticación. En la cuenta personal se recomienda agregar una llave de acceso y atender las sugerencias de la Revisión de Seguridad.
* Cada que se agregue o quite un integrante se revisan los permisos, y además cada trimestre.

### 2.5 Políticas de organización y controles propios

Revisión del 2026-12-12: `udg.mx` **no aplica ninguna** política relevante en el proyecto.

| Política | Valor efectivo |
|---|---|
| Políticas propias del proyecto | 0 |
| `iam.allowedPolicyMemberDomains` | `allowAll` |
| `gcp.resourceLocations` | `allowAll` |
| `iam.disableServiceAccountKeyCreation` | `enforce: false` |

El rol `owner` de proyecto no permite fijar políticas de organización, así que se implementan como **controles propios** en el paso 2 ([README_PLAN.md](../../README_PLAN.md), sección 6.4):

* Región única definida en Terraform, con una validación en CI que rechaza otras ubicaciones.
* Buckets con `public_access_prevention = enforced` y acceso uniforme a nivel de bucket.
* Nadie recibe permiso para crear llaves de cuentas de servicio. Hay una alerta por log si se crea una, y CI usa Workload Identity Federation.
* Alerta ante cualquier cambio de permisos (`SetIamPolicy`) en el proyecto, el bucket o los datasets.

### 2.6 Facturación

* El proyecto está ligado a una cuenta de facturación en **Free Trial**: crédito de MX$5,344, del que quedaban MX$4,971 el 2026-12-12, con **vencimiento el 23 de enero de 2027**.
* El gasto previo (MX$376 entre septiembre y diciembre de 2026) vino de dos proyectos ajenos a la tesis, que se **eliminaron** el 2026-12-12. `tesis-dbvector-llms` estaba en MX$0.
* **Budget de cuenta** `ehr-fases-1-4`:
  * MX$200 al mes, con alertas al 50, 90 y 100 %;
  * mide el gasto **antes de créditos** (`EXCLUDE_ALL_CREDITS`);
  * cubre toda la cuenta de facturación.
  * Solo avisa: no detiene recursos.
* Se hará el **Upgrade a cuenta de pago antes del paso 7** (primera carga de datos reales), para que el bucket y BigQuery no se detengan cuando venza el trial.

---

## 3. Consecuencias

**Positivas**
* Hay base legal y ética documentada para usar la nube.
* Costo y huella de carbono bajos.
* El proyecto no depende de una sola cuenta de alumno.
* El gasto se vigila desde el primer día.

**Negativas o costos**
* Como la organización no impone controles, la seguridad depende de que nuestra propia configuración sea correcta. Por eso hay que mantener Terraform, la validación en CI y las alertas.
* Hay que administrar dos proyectos (dev y prod).
* Hay que recordar el Upgrade antes del 23 de enero de 2027.

---

## 4. Riesgos residuales

| Riesgo | Mitigación | Dueño |
|---|---|---|
| **Permisos heredados de `udg.mx`:** `get-ancestors-iam-policy` es denegado, así que no podemos ver qué roles tienen los administradores de la organización sobre el proyecto | CMEK (llave en el proyecto), Data Access audit logs, alertas de IAM. Si el comité exige excluir a la organización de forma estricta, se migra el proyecto a otra organización | Responsable del estudio |
| **Una sola persona** con acceso (dos cuentas, mismo titular) | Agregar al director de tesis como tercer Owner cuando sea posible. Guardar los códigos de recuperación fuera de línea | Alumno |
| **Suspensión de la cuenta de alumno** al egresar | Owner de respaldo con Gmail. Evaluar transferir la propiedad a una cuenta de académico | Alumno |
| **Vence el Free Trial** y los recursos se detienen | Upgrade antes del paso 7, con el budget activo | Alumno |
| **Integrantes futuros externos a la UdeG** (por ejemplo, del IMSS) | Están permitidos (`allowAll`). Entran solo por el grupo, con alerta de IAM | Responsable del estudio |
| **Datos personales locales** (laptop y ramas de GitHub de la tesis) | Paso 1 del plan: inventario, revisión de GitHub, repositorio nuevo limpio | Alumno |

---

## 5. Pendientes para pasar a "Aceptado"

- [x] Referencia a la constancia del protocolo (2.1).
- [x] Re-aprobación vigente confirmada por el responsable del estudio (2.1). Copia del dictamen pendiente de archivar.
- [x] Verificación en dos pasos activa en ambas cuentas Owner (2.4).
- [x] Aceptado por el responsable del estudio (2026-12-12).
