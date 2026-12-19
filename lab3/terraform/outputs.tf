output "ingest_url" {
  value = "${trimsuffix(aws_apigatewayv2_stage.default.invoke_url, "/")}/measurements"
}

output "queue_url" {
  value = aws_sqs_queue.measurements.url
}
output "api_url" {
  value = trimsuffix(aws_apigatewayv2_stage.default.invoke_url, "/")
}