# Основна черга вимірювань
resource "aws_sqs_queue" "measurements" {
  name                       = "${var.project}-measurements"
  visibility_timeout_seconds = 60     # має бути більшим за час роботи функції-обробника
  message_retention_seconds  = 345600 # 4 доби
  receive_wait_time_seconds  = 20     # long polling
}