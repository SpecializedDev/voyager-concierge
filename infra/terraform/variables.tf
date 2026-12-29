variable "project_id" {
  description = "Google Cloud project ID for deploying Voyager Concierge."
  type        = string
}

variable "region" {
  description = "Google Cloud region for Cloud Run, Artifact Registry, and Vertex AI."
  type        = string
  default     = "us-central1"
}

variable "service_name" {
  description = "Cloud Run service name for Voyager Concierge."
  type        = string
  default     = "voyager-concierge"
}

variable "container_image" {
  description = "Full Artifact Registry container image URI."
  type        = string
}

variable "use_vertexai" {
  description = "Call Gemini through Vertex AI. If false, add an API key version to the secret first."
  type        = bool
  default     = true
}

variable "vertex_location" {
  description = "Vertex AI model endpoint location (use 'global' for Gemini 3/4 models)."
  type        = string
  default     = "global"
}

variable "fast_model" {
  description = "Fast model ID for lookup/research agents."
  type        = string
  default     = "gemini-3.8-flash"
}

variable "planning_model" {
  description = "Higher-reasoning model ID for coordination, planning, and booking agents."
  type        = string
  default     = "gemini-4-neon"
}
