resource "aws_s3_bucket" "camera" {
  bucket_prefix = "cloud-lab3-camera-"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "camera" {
  bucket = aws_s3_bucket.camera.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_vpc_endpoint" "s3" {
  vpc_id            = data.aws_vpc.default.id
  service_name      = "com.amazonaws.eu-north-1.s3"
  vpc_endpoint_type = "Gateway"
  route_table_ids   = data.aws_route_tables.dynamodb.ids
}

output "camera_bucket" {
  value = aws_s3_bucket.camera.bucket
}

resource "aws_iam_role_policy" "history_s3" {
  name = "cloud-lab3-history-s3"
  role = aws_iam_role.processing.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["s3:GetObject"]
      Resource = "${aws_s3_bucket.camera.arn}/camera/*"
    }]
  })
}

resource "aws_iam_role_policy" "ingest_s3" {
  name = "cloud-lab3-ingest-s3"
  role = aws_iam_role.ingest.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["s3:GetObject"]
      Resource = "${aws_s3_bucket.camera.arn}/camera/*"
    }]
  })
}
