data "archive_file" "history" {
  type        = "zip"
  source_file = "${path.module}/../functions/history/handler.py"
  output_path = "${path.module}/build/history.zip"
}

resource "aws_iam_role" "history" {
  name               = "${var.project}-history-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume.json
}

resource "aws_iam_role_policy_attachment" "history_vpc" {
  role       = aws_iam_role.history.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}

resource "aws_cloudwatch_log_group" "history" {
  name              = "/aws/lambda/${var.project}-history"
  retention_in_days = 7
}

resource "aws_lambda_function" "history" {
  function_name    = "${var.project}-history"
  role             = aws_iam_role.history.arn
  runtime          = "python3.12"
  handler          = "handler.handler"
  filename         = data.archive_file.history.output_path
  source_code_hash = data.archive_file.history.output_base64sha256
  layers           = [aws_lambda_layer_version.pg8000.arn]
  memory_size      = 256
  timeout          = 10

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
      API_KEY     = var.api_key
    }
  }

  depends_on = [
    aws_cloudwatch_log_group.history,
    aws_iam_role_policy_attachment.history_vpc,
  ]
}

# маршрут у тому самому HTTP API
resource "aws_apigatewayv2_integration" "history" {
  api_id                 = aws_apigatewayv2_api.http.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.history.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "history" {
  api_id    = aws_apigatewayv2_api.http.id
  route_key = "GET /sensors/{sensor_id}/history"
  target    = "integrations/${aws_apigatewayv2_integration.history.id}"
}

resource "aws_lambda_permission" "history_api" {
  statement_id  = "AllowApiGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.history.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.http.execution_arn}/*/*"
}