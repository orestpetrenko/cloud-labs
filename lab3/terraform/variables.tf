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
variable "db_identifier" {
  description = "Назва RDS-бази з лабораторних 1-2"
  type        = string
  default     = "posts-api-db"
}

variable "db_password" {
  description = "Пароль до бази (той самий, що в лабораторній 1)"
  type        = string
  sensitive   = true
}