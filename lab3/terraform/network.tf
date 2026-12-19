# Існуюча база з лабораторних 1-2 і її мережа
data "aws_db_instance" "main" {
  db_instance_identifier = var.db_identifier
}

data "aws_db_subnet_group" "main" {
  name = data.aws_db_instance.main.db_subnet_group
}

# Група безпеки для функцій, які ходять у базу
resource "aws_security_group" "functions" {
  name        = "${var.project}-functions-sg"
  description = "Lambda functions that connect to RDS"
  vpc_id      = data.aws_db_subnet_group.main.vpc_id

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# Дозволяємо функціям підключатись до бази на порт 5432
resource "aws_vpc_security_group_ingress_rule" "db_from_functions" {
  security_group_id            = tolist(data.aws_db_instance.main.vpc_security_groups)[0]
  referenced_security_group_id = aws_security_group.functions.id
  from_port                    = 5432
  to_port                      = 5432
  ip_protocol                  = "tcp"
  description                  = "PostgreSQL from lab3 Lambda functions"
}