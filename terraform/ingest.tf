resource "random_password" "api_key" {
  length  = 32
  special = false
}

data "archive_file" "ingest" {
  type        = "zip"
  source_dir  = "${path.module}/../functions/ingest"
  output_path = "${path.module}/ingest.zip"
  excludes    = ["__pycache__"]
}

resource "aws_cloudwatch_log_group" "ingest" {
  name              = "/aws/lambda/cloud-lab3-ingest"
  retention_in_days = 7
}

resource "aws_lambda_function" "ingest" {
  function_name = "cloud-lab3-ingest"
  role          = aws_iam_role.ingest.arn
  handler       = "main.handler"
  runtime       = "python3.12"

  filename         = data.archive_file.ingest.output_path
  source_code_hash = data.archive_file.ingest.output_base64sha256

  memory_size = 128
  timeout     = 10

  environment {
    variables = {
      QUEUE_URL     = aws_sqs_queue.measurements.url
      API_KEY       = random_password.api_key.result
      CAMERA_BUCKET = aws_s3_bucket.camera.bucket
    }
  }

  depends_on = [
    aws_iam_role_policy_attachment.ingest_logs,
    aws_iam_role_policy.ingest_sqs,
    aws_iam_role_policy.ingest_s3,
    aws_cloudwatch_log_group.ingest
  ]
}

output "api_key" {
  value     = random_password.api_key.result
  sensitive = true
}
