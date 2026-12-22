output "correos" {
  description = "Correo de cada cuenta de servicio, por nombre."
  value       = { for nombre, cuenta in google_service_account.this : nombre => cuenta.email }
}

output "miembros" {
  description = "Cuentas en el formato que usan los permisos de IAM."
  value       = { for nombre, cuenta in google_service_account.this : nombre => cuenta.member }
}
