variable "region" {
  type    = string
  default = "eu-central-1"
}

variable "project" {
  type    = string
  default = "iot"
}

variable "api_key" {
  description = "Ключ, який емулятор передає в заголовку x-api-key"
  type        = string
  sensitive   = true
}