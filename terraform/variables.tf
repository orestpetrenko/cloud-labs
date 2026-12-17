variable "region" {
  type    = string
  default = "eu-central-1"
}

variable "project" {
  type    = string
  default = "posts-api"
}

variable "db_username" {
  type    = string
  default = "app"
}

# пароль не має значення за замовчуванням - береться з terraform.tfvars
variable "db_password" {
  type      = string
  sensitive = true
}

variable "image_tag" {
  type    = string
  default = "v1"
}
variable "alert_email" {
  type    = string
  default = "orestpetrenko@gmail.com"
}