resource "google_billing_budget" "this" {
  billing_account = var.billing_account
  display_name    = var.nombre

  amount {
    specified_amount {
      currency_code = "MXN"
      units         = tostring(var.monto_mxn)
    }
  }

  # Mide el costo bruto.
  budget_filter {
    calendar_period        = "MONTH"
    credit_types_treatment = "EXCLUDE_ALL_CREDITS"
  }

  dynamic "threshold_rules" {
    for_each = var.umbrales

    content {
      threshold_percent = threshold_rules.value
      spend_basis       = "CURRENT_SPEND"
    }
  }

  lifecycle {
    prevent_destroy = true
  }
}
