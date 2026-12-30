module "project_base" {
  source = "../project_base"

  project_id = var.project_id

  apis = setunion(var.apis_extra, var.escaneo_vulnerabilidades ? ["containerscanning.googleapis.com"] : [], [
    "artifactregistry.googleapis.com",
    "bigquery.googleapis.com",
    "cloudkms.googleapis.com",
    "cloudresourcemanager.googleapis.com",
    "iam.googleapis.com",
    "iamcredentials.googleapis.com",
    "logging.googleapis.com",
    "monitoring.googleapis.com",
    "serviceusage.googleapis.com",
    "storage.googleapis.com",
    "sts.googleapis.com",
  ])
}

module "kms" {
  source = "../kms"

  project_id = var.project_id
  region     = var.region
  llavero    = "ehr"
  llaves     = ["raw", "bigquery"]

  depends_on = [module.project_base]
}

module "bucket_raw" {
  source = "../storage"

  project_id = var.project_id
  region     = var.region
  nombre     = "${var.project_id}-ehr-raw"
  kms_key_id = module.kms.llaves["raw"]

  retencion_dias = var.retencion_raw_dias

  labels = {
    componente = "raw"
    fase       = "archivo"
  }

  accesos = {
    uploader = {
      rol     = "roles/storage.objectCreator"
      miembro = module.iam.miembros["sa-uploader"]
    }
    etl = {
      rol     = "roles/storage.objectViewer"
      miembro = module.iam.miembros["sa-etl"]
    }
  }
}

module "iam" {
  source = "../iam"

  project_id = var.project_id

  cuentas = {
    sa-uploader = {
      descripcion = "Sube los PDF al bucket raw, sin poder leerlos"
    }
    sa-etl = {
      descripcion = "Extrae y anonimiza los PDF"
      roles       = ["roles/bigquery.jobUser"]
    }
    sa-sql-runner = {
      descripcion = "Transforma los datos anonimizados en BigQuery"
      roles       = ["roles/bigquery.jobUser"]
    }
  }

  depends_on = [module.project_base]
}

# Federación sin llaves: GitHub Actions cambia su token OIDC por uno de GCP.
module "github_wif" {
  source = "../github_wif"

  project_id      = var.project_id
  repositorio_id  = var.github.repositorio_id
  propietario_id  = var.github.propietario_id
  refs_permitidas = var.github.refs_permitidas

  depends_on = [module.project_base]
}

module "imagenes" {
  source = "../artifact_registry"

  project_id  = var.project_id
  region      = var.region
  nombre      = "ehr"
  descripcion = "Imágenes de los servicios de Cloud Run del pipeline"

  escaneo_vulnerabilidades = var.escaneo_vulnerabilidades

  labels = {
    componente = "imagenes"
    fase       = "procesamiento"
  }

  # Acceso directo de los workflows, sin cuenta de servicio intermedia.
  accesos = {
    github = {
      rol     = "roles/artifactregistry.writer"
      miembro = module.github_wif.principal_repositorio
    }
  }

  depends_on = [module.project_base]
}

module "bigquery" {
  source = "../bigquery"

  project_id = var.project_id
  region     = var.region
  kms_key_id = module.kms.llaves["bigquery"]

  expiracion_tablas_dias = var.expiracion_tablas_dias

  datasets = {
    ehr_ops = {
      descripcion = "Registro de ingesta, cuarentena y ejecuciones"
      escritores  = [module.iam.correos["sa-etl"]]
    }
    ehr_stg = {
      descripcion = "Extracción anonimizada, por tipo de documento"
      escritores  = [module.iam.correos["sa-etl"]]
      lectores    = [module.iam.correos["sa-sql-runner"]]
    }
    ehr_core = {
      descripcion = "Modelo relacional limpio"
      escritores  = [module.iam.correos["sa-sql-runner"]]
    }
    ehr_vector = {
      descripcion = "Fragmentos de notas y embeddings"
      escritores  = [module.iam.correos["sa-sql-runner"]]
    }
  }
}

module "monitoring" {
  source = "../monitoring"

  project_id = var.project_id
  correo     = var.correo_alertas

  retencion_dias = var.retencion_logs_dias

  servicios_auditados = [
    "cloudkms.googleapis.com",
    "dlp.googleapis.com",
    "storage.googleapis.com",
  ]

  alertas = {
    llave_cuenta_servicio = {
      titulo = "Se creó una llave de cuenta de servicio"
      accion = "El proyecto no usa llaves. Si no fuiste tú, bórrala y revisa los accesos."
      filtro = <<-EOT
        logName="projects/${var.project_id}/logs/cloudaudit.googleapis.com%2Factivity"
        protoPayload.methodName=~"(Create|Upload)ServiceAccountKey$"
      EOT
    }
    cambio_permisos = {
      titulo = "Cambiaron los permisos"
      accion = "Es normal tras un `terraform apply`. En otro caso, revisa quién hizo el cambio."
      filtro = <<-EOT
        logName="projects/${var.project_id}/logs/cloudaudit.googleapis.com%2Factivity"
        protoPayload.methodName=~"(?i)(SetIamPolicy|setIamPermissions|DatasetService\.(Update|Patch)Dataset)$"
      EOT
    }
    llave_kms = {
      titulo = "Se desactivó o destruyó una versión de llave KMS"
      accion = "Sin la llave, los datos no se pueden leer. Restaura la versión antes de que venza el plazo."
      filtro = <<-EOT
        logName="projects/${var.project_id}/logs/cloudaudit.googleapis.com%2Factivity"
        protoPayload.methodName=~"(Destroy|Update)CryptoKeyVersion$"
      EOT
    }
    lectura_raw = {
      titulo = "Alguien distinto de sa-etl leyó un PDF original"
      accion = "Los PDF tienen datos identificables. Confirma que la lectura estaba autorizada."
      filtro = <<-EOT
        logName="projects/${var.project_id}/logs/cloudaudit.googleapis.com%2Fdata_access"
        resource.type="gcs_bucket"
        resource.labels.bucket_name="${module.bucket_raw.nombre}"
        protoPayload.methodName="storage.objects.get"
        NOT protoPayload.authenticationInfo.principalEmail="${module.iam.correos["sa-etl"]}"
      EOT
    }
  }

  depends_on = [module.project_base]
}
