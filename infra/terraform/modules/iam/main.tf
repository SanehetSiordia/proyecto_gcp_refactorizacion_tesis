locals {
  # Una entrada por cada par cuenta-rol.
  roles = merge([
    for cuenta, datos in var.cuentas : {
      for rol in datos.roles : "${cuenta}:${rol}" => { cuenta = cuenta, rol = rol }
    }
  ]...)
}

resource "google_service_account" "this" {
  for_each = var.cuentas

  project      = var.project_id
  account_id   = each.key
  display_name = each.value.descripcion
}

resource "google_project_iam_member" "this" {
  for_each = local.roles

  project = var.project_id
  role    = each.value.rol
  member  = google_service_account.this[each.value.cuenta].member
}
