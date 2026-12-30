# RB-002 Arranque de un proyecto de GCP para Terraform

| Campo | Valor |
|---|---|
| Objetivo | Dejar un proyecto listo para que Terraform lo administre sin llaves de cuentas de servicio |
| Se usó en | `tesis-dbvector-llms` (prod, paso 2.2) y `tesis-dbvector-llms-dev` (dev, paso 2.8-A) |
| Quién lo ejecuta | Un Owner del proyecto, desde su terminal y con su propia cuenta |
| Tiempo | Unos 15 minutos |
| Costo | Centavos al mes por el bucket de estado |

> Este runbook **no contiene** correos, IDs de facturación ni el ID de la organización. Los comandos los obtienen de `gcloud` en el momento.

## Por qué existe

Terraform no puede crear la cuenta con la que él mismo se autentica ni el bucket donde guarda su estado. Esas piezas se crean una sola vez con `gcloud`; todo lo demás (APIs, KMS, buckets, datasets, cuentas del pipeline, auditoría y alertas) lo crea Terraform desde `infra/terraform/envs/<ambiente>`.

## Qué deja creado

| Recurso | Para qué |
|---|---|
| Proyecto con facturación | Contenedor de todo el ambiente |
| Cuenta `sa-terraform` | Identidad de Terraform. Nadie tiene llaves; las personas la **impersonan** |
| Bucket `<proyecto>-tfstate` | Estado de Terraform, con versiones y acceso público bloqueado |
| Roles propios `terraformBucketAdmin` y `terraformFoundation` | Permisos justos para lo que Terraform administra, sin leer datos |
| `projectIamAdmin` **con condición** | Terraform solo puede otorgar `bigquery.jobUser`, `dlp.user` y `aiplatform.user`. No puede hacerse Owner |

## Antes de empezar

* Terminal normal, **no de administrador** (UCRT64 o Git Bash).
* `gcloud auth list` muestra como activa la cuenta institucional.
* **Si `gcloud` ofrece activar una API que el runbook no pide, sobre todo Compute Engine, responde `N`.** Activarla crea la red `default` y una cuenta con rol Editor.
* El nombre visible del proyecto solo admite letras, números, espacios, guiones, apóstrofos y `!`. Sin paréntesis.

## 1. Variables

```bash
P=tesis-dbvector-llms-dev
SA=sa-terraform@$P.iam.gserviceaccount.com
YO=$(gcloud config get-value account 2>/dev/null | tr -d '\r')
ORG=$(gcloud projects describe tesis-dbvector-llms --format="value(parent.id)" | tr -d '\r')
BA=$(gcloud billing projects describe tesis-dbvector-llms --format="value(billingAccountName.basename())" | tr -d '\r')
```

`ORG` y `BA` se copian del proyecto prod. Para un proyecto nuevo sin referencia, consúltalos en la consola y **no los escribas en el repositorio**.

## 2. Proyecto y facturación

> Omite este paso si el proyecto ya existe (así fue con prod).

```bash
gcloud projects create $P --name="Tesis dbvector LLMs - dev" --organization=$ORG --labels=env=dev
gcloud billing projects link $P --billing-account=$BA --format="value(billingEnabled)"
```

## 3. APIs mínimas

El resto las activa el módulo `project_base`.

```bash
gcloud services enable cloudresourcemanager.googleapis.com iam.googleapis.com iamcredentials.googleapis.com serviceusage.googleapis.com storage.googleapis.com --project=$P
```

## 4. Cuenta de Terraform

```bash
gcloud iam service-accounts create sa-terraform --display-name="Terraform (IaC)" --project=$P
gcloud iam service-accounts add-iam-policy-binding $SA --member="user:$YO" --role="roles/iam.serviceAccountTokenCreator" --project=$P
```

Si el segundo comando dice que la cuenta no existe, espera un minuto: las cuentas nuevas tardan en propagarse.

## 5. Bucket de estado

```bash
gcloud storage buckets create gs://$P-tfstate --project=$P --location=us-central1 --default-storage-class=STANDARD --uniform-bucket-level-access --public-access-prevention --soft-delete-duration=7d
gcloud storage buckets update gs://$P-tfstate --versioning
gcloud storage buckets add-iam-policy-binding gs://$P-tfstate --member="serviceAccount:$SA" --role="roles/storage.objectAdmin"
```

## 6. Roles propios

**Si ya existen en prod**, cópialos. El proyecto de origen va en `--source-project`, no en el nombre del rol:

```bash
gcloud iam roles copy --source=terraformBucketAdmin --source-project=tesis-dbvector-llms --destination=terraformBucketAdmin --dest-project=$P
gcloud iam roles copy --source=terraformFoundation --source-project=tesis-dbvector-llms --destination=terraformFoundation --dest-project=$P
```

**Si es el primer proyecto**, créalos:

```bash
gcloud iam roles create terraformBucketAdmin --project=$P --title="Terraform Bucket Admin" --stage=GA --permissions=storage.buckets.create,storage.buckets.delete,storage.buckets.get,storage.buckets.getIamPolicy,storage.buckets.list,storage.buckets.setIamPolicy,storage.buckets.update
gcloud iam roles create terraformFoundation --project=$P --title="Terraform Foundation" --stage=GA --permissions=bigquery.datasets.create,bigquery.datasets.delete,bigquery.datasets.get,bigquery.datasets.getIamPolicy,bigquery.datasets.setIamPolicy,bigquery.datasets.update,bigquery.jobs.create,iam.serviceAccounts.create,iam.serviceAccounts.delete,iam.serviceAccounts.get,iam.serviceAccounts.list,iam.serviceAccounts.update,logging.buckets.get,logging.buckets.update,logging.notificationRules.create,logging.notificationRules.delete,logging.notificationRules.get,logging.notificationRules.list,logging.notificationRules.update,monitoring.alertPolicies.create,monitoring.alertPolicies.delete,monitoring.alertPolicies.get,monitoring.alertPolicies.list,monitoring.alertPolicies.update
```

## 7. Roles de `sa-terraform` en el proyecto

```bash
for R in roles/browser roles/serviceusage.serviceUsageAdmin roles/cloudkms.admin roles/artifactregistry.admin roles/iam.workloadIdentityPoolAdmin roles/monitoring.notificationChannelEditor projects/$P/roles/terraformBucketAdmin projects/$P/roles/terraformFoundation; do gcloud projects add-iam-policy-binding $P --member="serviceAccount:$SA" --role="$R" --condition=None --format="value(etag)"; done
gcloud projects add-iam-policy-binding $P --member="serviceAccount:$SA" --role="roles/resourcemanager.projectIamAdmin" --condition="^#^title=roles_permitidos#expression=api.getAttribute('iam.googleapis.com/modifiedGrantsByRole', []).hasOnly(['roles/bigquery.jobUser', 'roles/dlp.user', 'roles/aiplatform.user'])" --format="value(etag)"
```

Si un paso futuro necesita otorgar otro rol de proyecto, se agrega a la lista de la condición con este mismo comando, a mano y nunca desde Terraform.

**Solo en el ambiente que administra el budget (prod):** `sa-terraform` necesita `roles/billing.costsManager` sobre la cuenta de facturación.

```bash
gcloud billing accounts add-iam-policy-binding $BA --member="serviceAccount:$SA" --role="roles/billing.costsManager"
```

## 8. Comprobar

```bash
gcloud projects get-iam-policy $P --flatten=bindings --filter="bindings.members:$SA" --format="table(bindings.role,bindings.condition.title)"
gcloud storage ls gs://$P-tfstate --impersonate-service-account=$SA && echo "impersonación OK"
```

Esperado: 9 roles, `roles_permitidos` solo en `projectIamAdmin`, e `impersonación OK`.

## 9. Primera ejecución de Terraform

```bash
cp infra/terraform/envs/dev/terraform.tfvars.example infra/terraform/envs/dev/terraform.tfvars
# Edita terraform.tfvars con el correo real. Está en .gitignore.
terraform -chdir=infra/terraform/envs/dev init
terraform -chdir=infra/terraform/envs/dev plan -out=dev.tfplan
terraform -chdir=infra/terraform/envs/dev apply dev.tfplan
terraform -chdir=infra/terraform/envs/dev plan   # Esperado: No changes
```

Si el `apply` falla con un error de la llave al crear el bucket o los datasets, el permiso de la cuenta interna aún no se propaga: espera un minuto, repite `plan -out` y `apply`.

## Problemas conocidos

| Síntoma | Causa | Solución |
|---|---|---|
| `project display name contains invalid characters` | Paréntesis u otros símbolos en `--name` | Usa solo letras, números, espacios y guiones |
| `The role id should not include any 'projects/' ... prefix` | Ruta completa en `--source` de `roles copy` | Usa `--source=<rol> --source-project=<proyecto>` |
| `403` justo después de asignar un rol | Propagación de IAM | Espera de 1 a 2 minutos y repite |
| `bq: python3.14: command not found` en UCRT64 | `bq` busca un Python que no está en el `PATH` de UCRT64 | Usa `bq` desde PowerShell, o `terraform` y `gcloud` para revisar |
| Un `plan` muestra cambios en filtros de alertas sin haberlos tocado | El archivo se guardó con CRLF | El módulo `monitoring` ya quita los `\r`. En VS Code, `files.eol` = `\n` |
| Una alerta nueva no dispara | Las alertas por registros tardan unos minutos en activarse | Prueba 5 a 10 minutos después del `apply` |
