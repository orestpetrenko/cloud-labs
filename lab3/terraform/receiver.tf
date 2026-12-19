# Спільна політика: роль може взяти на себе лише сервіс Lambda
data "aws_iam_policy_document" "lambda_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

data "archive_file" "receiver" {
  type        = "zip"
  source_file = "${path.module}/../functions/receiver/handler.py"
  output_path = "${path.module}/build/receiver.zip"
}

resource "aws_iam_role" "receiver" {
  name               = "${var.project}-receiver-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume.json
}

resource "aws_iam_role_policy_attachment" "receiver_logs" {
  role       = aws_iam_role.receiver.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# приймач може лише відправляти в одну чергу, більше нічого
resource "aws_iam_role_policy" "receiver_sqs" {
  role = aws_iam_role.receiver.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "sqs:SendMessage"
      Resource = aws_sqs_queue.measurements.arn
    }]
  })
}

resource "aws_cloudwatch_log_group" "receiver" {
  name              = "/aws/lambda/${var.project}-receiver"
  retention_in_days = 7
}

resource "aws_lambda_function" "receiver" {
  function_name    = "${var.project}-receiver"
  role             = aws_iam_role.receiver.arn
  runtime          = "python3.12"
  handler          = "handler.handler"
  filename         = data.archive_file.receiver.output_path
  source_code_hash = data.archive_file.receiver.output_base64sha256
  memory_size      = 256
  timeout          = 5

  environment {
    variables = {
      QUEUE_URL = aws_sqs_queue.measurements.url
      API_KEY   = var.api_key
    }
  }

  depends_on = [aws_cloudwatch_log_group.receiver]
}