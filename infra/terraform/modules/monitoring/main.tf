# Registra quién lee y escribe datos. BigQuery ya lo hace siempre.
resource "google_project_iam_audit_config" "this" {
  for_each = var.servicios_auditados

  project = var.project_id
  service = each.value

  dynamic "audit_log_config" {
    for_each = toset(["ADMIN_READ", "DATA_READ", "DATA_WRITE"])

    content {
      log_type = audit_log_config.value
    }
  }
}

# El bucket _Default ya existe: Terraform solo cambia su retención.
resource "google_logging_project_bucket_config" "default" {
  project        = var.project_id
  location       = "global"
  bucket_id      = "_Default"
  retention_days = var.retencion_dias
}

resource "google_monitoring_notification_channel" "correo" {
  project      = var.project_id
  display_name = "Alertas de seguridad"
  type         = "email"

  labels = {
    email_address = var.correo
  }
}

resource "google_monitoring_alert_policy" "this" {
  for_each = var.alertas

  project               = var.project_id
  display_name          = each.value.titulo
  combiner              = "OR"
  severity              = "WARNING"
  notification_channels = [google_monitoring_notification_channel.correo.id]

  conditions {
    display_name = each.value.titulo

    condition_matched_log {
      # Quita los \r que deja un editor de Windows (CRLF).
      filter = replace(each.value.filtro, "\r", "")
    }
  }

  # Un correo cada 5 minutos como máximo; el aviso se cierra en un día.
  alert_strategy {
    auto_close = "86400s"

    notification_rate_limit {
      period = "300s"
    }
  }

  documentation {
    content   = each.value.accion
    mime_type = "text/markdown"
  }
}
