data "archive_file" "processor" {
  type        = "zip"
  source_file = "${path.module}/../functions/processor/handler.py"
  output_path = "${path.module}/build/processor.zip"
}

resource "aws_iam_role" "processor" {
  name               = "${var.project}-processor-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume.json
}

# логи + робота в VPC (мережеві інтерфейси)
resource "aws_iam_role_policy_attachment" "processor_vpc" {
  role       = aws_iam_role.processor.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}

# читання і видалення повідомлень з черги
resource "aws_iam_role_policy_attachment" "processor_sqs" {
  role       = aws_iam_role.processor.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaSQSQueueExecutionRole"
}

resource "aws_cloudwatch_log_group" "processor" {
  name              = "/aws/lambda/${var.project}-processor"
  retention_in_days = 7
}

resource "aws_lambda_function" "processor" {
  function_name    = "${var.project}-processor"
  role             = aws_iam_role.processor.arn
  runtime          = "python3.12"
  handler          = "handler.handler"
  filename         = data.archive_file.processor.output_path
  source_code_hash = data.archive_file.processor.output_base64sha256
  layers           = [aws_lambda_layer_version.pg8000.arn]
  memory_size      = 256
  timeout          = 20 # менше за visibility timeout черги (60 с)

  vpc_config {
    subnet_ids         = data.aws_db_subnet_group.main.subnet_ids
    security_group_ids = [aws_security_group.functions.id]
  }

  environment {
    variables = {
      DB_HOST     = data.aws_db_instance.main.address
      DB_PORT     = tostring(data.aws_db_instance.main.port)
      DB_NAME     = data.aws_db_instance.main.db_name
      DB_USER     = data.aws_db_instance.main.master_username
      DB_PASSWORD = var.db_password
    }
  }

  depends_on = [
    aws_cloudwatch_log_group.processor,
    aws_iam_role_policy_attachment.processor_vpc,
  ]
}

# Тригер: нові повідомлення в черзі запускають функцію
resource "aws_lambda_event_source_mapping" "processor" {
  event_source_arn                   = aws_sqs_queue.measurements.arn
  function_name                      = aws_lambda_function.processor.arn
  batch_size                         = 10
  maximum_batching_window_in_seconds = 1
  function_response_types            = ["ReportBatchItemFailures"]

  scaling_config {
    maximum_concurrency = 2 # не більше 2 одночасних функцій = не більше 2 з'єднань до бази
  }
}