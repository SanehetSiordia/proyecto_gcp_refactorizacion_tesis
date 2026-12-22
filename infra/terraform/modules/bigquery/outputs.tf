output "datasets" {
  description = "Nombres de los datasets."
  value       = sort([for d in google_bigquery_dataset.this : d.dataset_id])
}
