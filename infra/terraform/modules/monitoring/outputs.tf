output "alertas" {
  description = "Títulos de las alertas activas."
  value       = sort([for a in google_monitoring_alert_policy.this : a.display_name])
}
