output "llaves" {
  description = "ID completo de cada llave, por nombre."
  value       = { for nombre, llave in google_kms_crypto_key.this : nombre => llave.id }
}
