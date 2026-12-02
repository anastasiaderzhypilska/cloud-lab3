resource "aws_iam_role" "presigned" {
  name = "cloud-lab3-presigned-role"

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

resource "aws_iam_role_policy_attachment" "presigned_logs" {
  role       = aws_iam_role.presigned.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "presigned_s3" {
  name = "cloud-lab3-presigned-s3"
  role = aws_iam_role.presigned.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["s3:PutObject"]
      Resource = "${aws_s3_bucket.camera.arn}/camera/*"
    }]
  })
}

data "archive_file" "presigned" {
  type        = "zip"
  source_dir  = "${path.module}/../functions/presigned"
  output_path = "${path.module}/presigned.zip"
  excludes    = ["__pycache__"]
}

resource "aws_cloudwatch_log_group" "presigned" {
  name              = "/aws/lambda/cloud-lab3-presigned"
  retention_in_days = 7
}

resource "aws_lambda_function" "presigned" {
  function_name    = "cloud-lab3-presigned"
  role             = aws_iam_role.presigned.arn
  handler          = "main.handler"
  runtime          = "python3.12"
  filename         = data.archive_file.presigned.output_path
  source_code_hash = data.archive_file.presigned.output_base64sha256

  memory_size = 128
  timeout     = 10

  environment {
    variables = {
      CAMERA_BUCKET = aws_s3_bucket.camera.bucket
      API_KEY       = random_password.api_key.result
    }
  }

  depends_on = [
    aws_iam_role_policy_attachment.presigned_logs,
    aws_iam_role_policy.presigned_s3,
    aws_cloudwatch_log_group.presigned
  ]
}

resource "aws_apigatewayv2_integration" "presigned" {
  api_id                 = aws_apigatewayv2_api.iot.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.presigned.invoke_arn
  integration_method     = "POST"
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "presigned" {
  api_id    = aws_apigatewayv2_api.iot.id
  route_key = "POST /camera/upload-url"
  target    = "integrations/${aws_apigatewayv2_integration.presigned.id}"
}

resource "aws_lambda_permission" "presigned_api" {
  statement_id  = "AllowPresignedAPI"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.presigned.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.iot.execution_arn}/*/POST/camera/upload-url"
}

output "camera_upload_endpoint" {
  value = "${aws_apigatewayv2_api.iot.api_endpoint}/camera/upload-url"
}
