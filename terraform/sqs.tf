resource "aws_sqs_queue" "dlq" {
  name                      = "cloud-lab3-dlq"
  message_retention_seconds = 1209600
}

resource "aws_sqs_queue" "measurements" {
  name                       = "cloud-lab3-measurements"
  visibility_timeout_seconds = 180
  message_retention_seconds  = 86400

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dlq.arn
    maxReceiveCount     = 3
  })
}

output "queue_url" {
  value = aws_sqs_queue.measurements.url
}

output "dlq_url" {
  value = aws_sqs_queue.dlq.url
}
