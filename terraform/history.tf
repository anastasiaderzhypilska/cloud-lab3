data "archive_file" "history" {
  type        = "zip"
  source_dir  = "${path.module}/../functions/history"
  output_path = "${path.module}/history.zip"
  excludes    = ["__pycache__"]
}

resource "aws_cloudwatch_log_group" "history" {
  name              = "/aws/lambda/cloud-lab3-history"
  retention_in_days = 7
}

resource "aws_lambda_function" "history" {
  function_name    = "cloud-lab3-history"
  role             = aws_iam_role.processing.arn
  handler          = "main.handler"
  runtime          = "python3.12"
  filename         = data.archive_file.history.output_path
  source_code_hash = data.archive_file.history.output_base64sha256

  memory_size = 256
  timeout     = 15

  layers = [aws_lambda_layer_version.postgres.arn]

  vpc_config {
    subnet_ids         = data.aws_subnets.default.ids
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = {
      CAMERA_BUCKET  = aws_s3_bucket.camera.bucket
      DYNAMODB_TABLE = aws_dynamodb_table.measurements.name
      DB_HOST        = aws_db_instance.main.address
      DB_NAME        = aws_db_instance.main.db_name
      DB_USER        = aws_db_instance.main.username
      DB_PASSWORD    = random_password.database.result
      API_KEY        = random_password.api_key.result
    }
  }

  depends_on = [
    aws_iam_role_policy.history_s3,
    aws_vpc_endpoint.s3,
    aws_iam_role_policy.processing_dynamodb,
    aws_vpc_endpoint.dynamodb,
    aws_iam_role_policy_attachment.processing_vpc,
    aws_cloudwatch_log_group.history
  ]
}

resource "aws_apigatewayv2_integration" "history" {
  api_id                 = aws_apigatewayv2_api.iot.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.history.invoke_arn
  integration_method     = "POST"
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "history" {
  api_id    = aws_apigatewayv2_api.iot.id
  route_key = "GET /sensors/{sensor_id}/history"
  target    = "integrations/${aws_apigatewayv2_integration.history.id}"
}

resource "aws_lambda_permission" "history_api" {
  statement_id  = "AllowHistoryAPI"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.history.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.iot.execution_arn}/*/GET/sensors/*/history"
}

output "history_endpoint" {
  value = "${aws_apigatewayv2_api.iot.api_endpoint}/sensors/{sensor_id}/history"
}
