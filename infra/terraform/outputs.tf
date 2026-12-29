output "service_url" {
  description = "HTTPS endpoint of the deployed Voyager Concierge Cloud Run service."
  value       = google_cloud_run_v2_service.voyager_service.uri
}

output "runtime_service_account_email" {
  description = "Least-privilege service account email assigned to the agent."
  value       = google_service_account.agent_runtime.email
}

output "artifact_registry_repo" {
  description = "Artifact Registry repository ID."
  value       = google_artifact_registry_repository.agent_images.repository_id
}
