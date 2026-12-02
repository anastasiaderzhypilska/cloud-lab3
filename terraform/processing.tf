resource "aws_iam_role" "processing" {
  name = "cloud-lab3-processing-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Service = "lambda.amazonaws.com"
      }
      Action = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "processing_vpc" {
  role       = aws_iam_role.processing.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}

resource "aws_iam_role_policy" "processing_sqs" {
  name = "cloud-lab3-processing-sqs"
  role = aws_iam_role.processing.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "sqs:ReceiveMessage",
        "sqs:DeleteMessage",
        "sqs:GetQueueAttributes"
      ]
      Resource = aws_sqs_queue.measurements.arn
    }]
  })
}

data "archive_file" "postgres_layer" {
  type        = "zip"
  source_dir  = "${path.module}/../functions/layers/postgres"
  output_path = "${path.module}/postgres_layer.zip"
}

resource "aws_lambda_layer_version" "postgres" {
  layer_name               = "cloud-lab3-postgres"
  filename                 = data.archive_file.postgres_layer.output_path
  source_code_hash         = data.archive_file.postgres_layer.output_base64sha256
  compatible_runtimes      = ["python3.12"]
  compatible_architectures = ["x86_64"]
}

data "archive_file" "processing" {
  type        = "zip"
  source_dir  = "${path.module}/../functions/processing"
  output_path = "${path.module}/processing.zip"
  excludes    = ["__pycache__"]
}

resource "aws_cloudwatch_log_group" "processing" {
  name              = "/aws/lambda/cloud-lab3-processing"
  retention_in_days = 7
}

resource "aws_lambda_function" "processing" {
  function_name    = "cloud-lab3-processing"
  role             = aws_iam_role.processing.arn
  handler          = "main.handler"
  runtime          = "python3.12"
  filename         = data.archive_file.processing.output_path
  source_code_hash = data.archive_file.processing.output_base64sha256

  memory_size = 256
  timeout     = 30

  layers = [aws_lambda_layer_version.postgres.arn]

  vpc_config {
    subnet_ids         = data.aws_subnets.default.ids
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = {
      DYNAMODB_TABLE = aws_dynamodb_table.measurements.name
      DB_HOST        = aws_db_instance.main.address
      DB_NAME        = aws_db_instance.main.db_name
      DB_USER        = aws_db_instance.main.username
      DB_PASSWORD    = random_password.database.result
    }
  }

  depends_on = [
    aws_iam_role_policy.processing_dynamodb,
    aws_vpc_endpoint.dynamodb,
    aws_iam_role_policy_attachment.processing_vpc,
    aws_iam_role_policy.processing_sqs,
    aws_cloudwatch_log_group.processing,
  ]
}

resource "aws_lambda_event_source_mapping" "processing" {
  event_source_arn = aws_sqs_queue.measurements.arn
  function_name    = aws_lambda_function.processing.arn
  batch_size       = 10
  enabled          = true

  scaling_config {
    maximum_concurrency = 2
  }

  function_response_types = ["ReportBatchItemFailures"]
}
