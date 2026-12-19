# Шар (layer) з драйвером PostgreSQL pg8000 - спільний для функцій, які працюють з базою.
# Збирається командою: pip install pg8000==1.31.8 --target build/layer/python
data "archive_file" "pg8000_layer" {
  type        = "zip"
  source_dir  = "${path.module}/build/layer"
  output_path = "${path.module}/build/pg8000-layer.zip"
}

resource "aws_lambda_layer_version" "pg8000" {
  layer_name          = "${var.project}-pg8000"
  filename            = data.archive_file.pg8000_layer.output_path
  source_code_hash    = data.archive_file.pg8000_layer.output_base64sha256
  compatible_runtimes = ["python3.12"]
}