resource "aws_dynamodb_table" "measurements" {
  name         = "cloud-lab3-raw-measurements"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "sensor_id"
  range_key    = "measured_at"

  attribute {
    name = "sensor_id"
    type = "S"
  }

  attribute {
    name = "measured_at"
    type = "S"
  }
}

resource "aws_vpc_endpoint" "dynamodb" {
  vpc_id            = data.aws_vpc.default.id
  service_name      = "com.amazonaws.eu-north-1.dynamodb"
  vpc_endpoint_type = "Gateway"

  route_table_ids = data.aws_route_tables.dynamodb.ids
}

data "aws_route_tables" "dynamodb" {
  vpc_id = data.aws_vpc.default.id
}

resource "aws_iam_role_policy" "processing_dynamodb" {
  name = "cloud-lab3-dynamodb-access"
  role = aws_iam_role.processing.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "dynamodb:PutItem",
        "dynamodb:GetItem",
        "dynamodb:Query"
      ]
      Resource = aws_dynamodb_table.measurements.arn
    }]
  })
}

output "dynamodb_table" {
  value = aws_dynamodb_table.measurements.name
}
