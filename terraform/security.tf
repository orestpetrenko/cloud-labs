# балансувальник - єдине, що відкрито в інтернет
resource "aws_security_group" "alb" {
  name        = "${var.project}-alb-sg"
  description = "ALB - HTTP from internet"
  vpc_id      = aws_vpc.main.id

  ingress {
    description = "HTTP from internet"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# контейнер - порт 8000 приймає тільки від security group балансувальника
resource "aws_security_group" "app" {
  name        = "${var.project}-app-sg"
  description = "App - only from ALB"
  vpc_id      = aws_vpc.main.id

  ingress {
    description     = "App port only from ALB"
    from_port       = 8000
    to_port         = 8000
    protocol        = "tcp"
    security_groups = [aws_security_group.alb.id]
  }

  # вихід потрібен, щоб тягнути образ з ECR, писати логи і ходити в базу
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# база - порт 5432 приймає тільки від security group застосунку
resource "aws_security_group" "db" {
  name        = "${var.project}-db-sg"
  description = "DB - only from app"
  vpc_id      = aws_vpc.main.id

  ingress {
    description     = "Postgres only from app"
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.app.id]
  }
}