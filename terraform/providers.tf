terraform {
  required_version = ">= 1.6"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = var.region

  # ці теги автоматично ставляться на всі ресурси
  default_tags {
    tags = {
      Project = "cloud-labs"
      Owner   = "orest-petrenko"
    }
  }
}