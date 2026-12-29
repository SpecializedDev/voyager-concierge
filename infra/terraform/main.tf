terraform {
  required_version = ">= 1.6.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = ">= 6.0.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

locals {
  required_apis = toset([
    "aiplatform.googleapis.com",
    "artifactregistry.googleapis.com",
    "cloudtrace.googleapis.com",
    "dlp.googleapis.com",
    "logging.googleapis.com",
    "run.googleapis.com",
    "secretmanager.googleapis.com",
  ])

  runtime_roles = toset([
    "roles/aiplatform.user",
    "roles/cloudtrace.agent",
    "roles/dlp.user",
    "roles/logging.logWriter",
  ])
}

resource "google_project_service" "enabled_apis" {
  for_each           = local.required_apis
  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

resource "google_service_account" "agent_runtime" {
  account_id   = "${var.service_name}-sa"
  display_name = "Voyager Concierge Runtime Service Account"
  description  = "Least-privilege identity for Voyager Concierge Agent."
}

resource "google_project_iam_member" "agent_runtime_roles" {
  for_each = local.runtime_roles
  project  = var.project_id
  role     = each.value
  member   = "serviceAccount:${google_service_account.agent_runtime.email}"
}

resource "google_artifact_registry_repository" "agent_images" {
  location      = var.region
  repository_id = var.service_name
  description   = "Container images for Voyager Concierge Agent."
  format        = "DOCKER"

  depends_on = [google_project_service.enabled_apis]
}

resource "google_secret_manager_secret" "google_api_key" {
  secret_id = "voyager-google-api-key"

  replication {
    auto {}
  }

  depends_on = [google_project_service.enabled_apis]
}

resource "google_secret_manager_secret_iam_member" "agent_reads_api_key" {
  secret_id = google_secret_manager_secret.google_api_key.id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.agent_runtime.email}"
}

resource "google_cloud_run_v2_service" "voyager_service" {
  name     = var.service_name
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.agent_runtime.email

    containers {
      image = var.container_image

      ports {
        container_port = 8080
      }

      env {
        name  = "GOOGLE_CLOUD_PROJECT"
        value = var.project_id
      }

      env {
        name  = "GOOGLE_CLOUD_LOCATION"
        value = var.vertex_location
      }

      env {
        name  = "VOYAGER_FAST_MODEL"
        value = var.fast_model
      }

      env {
        name  = "VOYAGER_PLANNING_MODEL"
        value = var.planning_model
      }

      env {
        name  = "GOOGLE_GENAI_USE_VERTEXAI"
        value = upper(tostring(var.use_vertexai))
      }

      env {
        name  = "VOYAGER_ENABLE_CLOUD_DLP"
        value = "TRUE"
      }

      env {
        name  = "VOYAGER_ENABLE_CLOUD_TRACE"
        value = "TRUE"
      }

      env {
        name  = "VOYAGER_API_KEY_SECRET_ID"
        value = google_secret_manager_secret.google_api_key.secret_id
      }
    }
  }

  depends_on = [
    google_project_service.enabled_apis,
    google_project_iam_member.agent_runtime_roles,
    google_secret_manager_secret_iam_member.agent_reads_api_key,
  ]
}
