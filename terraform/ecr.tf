# приватний реєстр образів
resource "aws_ecr_repository" "app" {
  name                 = var.project
  image_tag_mutability = "MUTABLE"
  # дозволяє destroy видалити репозиторій разом з образами
  force_delete = true

  image_scanning_configuration {
    scan_on_push = true
  }
}