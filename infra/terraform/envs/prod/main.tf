module "project_base" {
  source = "../../modules/project_base"

  project_id = var.project_id

  apis = [
    "bigquery.googleapis.com",
    "billingbudgets.googleapis.com",
    "cloudbilling.googleapis.com",
    "cloudkms.googleapis.com",
    "cloudresourcemanager.googleapis.com",
    "iam.googleapis.com",
    "iamcredentials.googleapis.com",
    "logging.googleapis.com",
    "monitoring.googleapis.com",
    "serviceusage.googleapis.com",
    "storage.googleapis.com",
  ]
}

module "budget_cuenta" {
  source = "../../modules/budget"

  billing_account = var.billing_account
  nombre          = "ehr-fases-1-4"
  monto_mxn       = 200
}

module "kms" {
  source = "../../modules/kms"

  project_id = var.project_id
  region     = var.region
  llavero    = "ehr"
  llaves     = ["raw", "bigquery"]

  depends_on = [module.project_base]
}

module "bucket_raw" {
  source = "../../modules/storage"

  project_id = var.project_id
  region     = var.region
  nombre     = "${var.project_id}-ehr-raw"
  kms_key_id = module.kms.llaves["raw"]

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
  source = "../../modules/iam"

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

module "bigquery" {
  source = "../../modules/bigquery"

  project_id = var.project_id
  region     = var.region
  kms_key_id = module.kms.llaves["bigquery"]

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
