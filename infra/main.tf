# The same API on AWS, optional: API Gateway, Lambda, DynamoDB and KMS.
#
# What it does: describes the cloud version; the laptop version needs none of it.
# Who calls it: a person with an own AWS account. The CI only checks the syntax and the types.
# Limit: this file was validated and never applied, so nothing here is proved by a real run.
#
#   client with IAM login -> API Gateway -> Lambda -> KMS signs
#                                             |
#                                             +----> DynamoDB stores for 90 days

# Versions that this file was checked with.
terraform {
  # OpenTofu 1.6 and later read this file in the same way.
  required_version = ">= 1.6"
  # Providers translate resources into API calls.
  required_providers {
    # The AWS services.
    aws = { source = "hashicorp/aws", version = "~> 6.0" }
    # Packs the source code into a zip file.
    archive = { source = "hashicorp/archive", version = "~> 2.4" }
  }
}

# Where the data lives; a legal question as much as a technical one.
variable "region" {
  # Region names are text.
  type = string
  # The cheapest region; choose one in the country of the customers for real data.
  default = "us-east-1"
}

# One prefix for all names, so two copies can live in one account.
variable "name" {
  # Names are text.
  type = string
  # The same name as the repository's package.
  default = "scoring-api"
}

# The account comes from the login of the person, never from this file.
provider "aws" {
  # All resources share one region.
  region = var.region
}

# Holds the scores; DynamoDB can check and write in one step, which retries need.
resource "aws_dynamodb_table" "scores" {
  # The function reads this name from its environment.
  name = "${var.name}-scores"
  # Pay per request: no cost while nobody calls.
  billing_mode = "PAY_PER_REQUEST"
  # One key that holds client and id, so nobody can ask for an id alone.
  hash_key = "pk"
  # A wrong command cannot delete the table.
  deletion_protection_enabled = true

  # DynamoDB wants the type of key fields only.
  attribute {
    # The key named above.
    name = "pk"
    # S means text in DynamoDB.
    type = "S"
  }

  # Removes expired rows without cost, but only within a few days; the code checks the date itself.
  ttl {
    # Seconds since 1970, written by the service.
    attribute_name = "expires_at"
    # Without this line the attribute has no effect.
    enabled = true
  }

  # Backups for each second, against a wrong deploy.
  point_in_time_recovery {
    # Trade-off: an erased score stays in the backup until the period ends.
    enabled = true
    # Seven days instead of the usual 35, so an erase is complete within a week.
    recovery_period_in_days = 7
  }
}

# Signs the fingerprints; the key never leaves KMS, so no code and no person can copy it.
resource "aws_kms_key" "mac" {
  # Shown in the console of AWS.
  description = "Signs the input fingerprints of the scoring API"
  # The key can only create and check signatures, never encrypt.
  key_usage = "GENERATE_VERIFY_MAC"
  # HMAC with SHA-256, the same function as on the laptop.
  customer_master_key_spec = "HMAC_256"
  # Losing the key would break all retries, so there is time to change one's mind.
  deletion_window_in_days = 30
}

# The package: only Python files and the model, so the function starts fast.
data "archive_file" "code" {
  # Lambda accepts zip files.
  type = "zip"
  # The package folder and its parent, so the import name stays the same.
  source_dir = "${path.module}/../src"
  # Ignored by Git, because it can be built again.
  output_path = "${path.module}/build/lambda.zip"
  # Caches and the laptop console are not needed in the cloud.
  excludes = ["**/__pycache__/**", "**/*.egg-info/**", "**/web/**"]
}

# The identity of the function.
resource "aws_iam_role" "lambda" {
  # A clear name helps in the audit log.
  name = "${var.name}-lambda"
  # Only the Lambda service may use this role.
  assume_role_policy = jsonencode({
    # The version of the policy language, not a date of ours.
    Version = "2012-10-17"
    # One rule is enough for one service.
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "lambda.amazonaws.com" } }]
  })
}

# Created here, because a log group made by Lambda itself would keep logs for ever.
resource "aws_cloudwatch_log_group" "lambda" {
  # Lambda writes to exactly this name.
  name = "/aws/lambda/${var.name}"
  # Logs hold no inputs and no ids, and still they expire.
  retention_in_days = 30
}

# The least that the function needs: no Scan and no Query, so it can never list scores.
resource "aws_iam_role_policy" "lambda" {
  # Attached to the role above.
  role = aws_iam_role.lambda.id
  # Three rules, one per service.
  policy = jsonencode({
    # The version of the policy language.
    Version = "2012-10-17"
    # Each rule names exact actions and one exact resource.
    Statement = [
      # Put creates, Get reads, Update erases the content of a row.
      { Effect = "Allow", Action = ["dynamodb:PutItem", "dynamodb:GetItem", "dynamodb:UpdateItem"], Resource = aws_dynamodb_table.scores.arn },
      # Sign only; the function cannot change or delete the key.
      { Effect = "Allow", Action = "kms:GenerateMac", Resource = aws_kms_key.mac.arn },
      # Write to its own log group and no other.
      { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.lambda.arn}:*" },
    ]
  })
}

# Runs the same rules as the laptop; no server to patch, and no cost while idle.
resource "aws_lambda_function" "api" {
  # The log group above expects this name.
  function_name = var.name
  # The rights defined above.
  role = aws_iam_role.lambda.arn
  # boto3 is part of this runtime, so the package needs no other library.
  runtime = "python3.13"
  # Arm processors cost less for the same work.
  architectures = ["arm64"]
  # Module and function that AWS calls.
  handler = "scoring_api.aws_lambda.lambda_handler"
  # The zip file built above.
  filename = data.archive_file.code.output_path
  # A new hash means new code, so an unchanged package is not uploaded.
  source_code_hash = data.archive_file.code.output_base64sha256
  # A choice to measure, not a measured value; more memory also means more processor.
  memory_size = 256
  # A stuck call must end before the client gives up.
  timeout = 5

  # Names only: there is no secret here.
  environment {
    # Table and key are created in this file.
    variables = { TABLE_NAME = aws_dynamodb_table.scores.name, MAC_KEY_ID = aws_kms_key.mac.key_id }
  }

  # The log group and the rights must exist before the first call.
  depends_on = [aws_cloudwatch_log_group.lambda, aws_iam_role_policy.lambda]
}

# The public address of the API.
resource "aws_apigatewayv2_api" "api" {
  # Shown in the console of AWS.
  name = var.name
  # The HTTP type costs less than the REST type and is enough here.
  protocol_type = "HTTP"
}

# Connects the address with the function.
resource "aws_apigatewayv2_integration" "lambda" {
  # The API above.
  api_id = aws_apigatewayv2_api.api.id
  # Hand the whole request to the function.
  integration_type = "AWS_PROXY"
  # The address by which API Gateway calls Lambda.
  integration_uri = aws_lambda_function.api.invoke_arn
  # The event format that aws_lambda.py reads.
  payload_format_version = "2.0"
}

# Three routes; there is none that lists scores.
resource "aws_apigatewayv2_route" "routes" {
  # One route per verb.
  for_each = toset(["POST /scores", "GET /scores/{id}", "DELETE /scores/{id}"])
  # The API above.
  api_id = aws_apigatewayv2_api.api.id
  # Verb and path from the list.
  route_key = each.value
  # All routes lead to the same function.
  target = "integrations/${aws_apigatewayv2_integration.lambda.id}"
  # AWS checks the signature of the caller before our code runs.
  authorization_type = "AWS_IAM"
}

# Makes the routes reachable.
resource "aws_apigatewayv2_stage" "default" {
  # The API above.
  api_id = aws_apigatewayv2_api.api.id
  # This name keeps the URL free of a prefix.
  name = "$default"
  # A change goes live without an extra step.
  auto_deploy = true

  # A client in a loop must not create a large bill.
  default_route_settings {
    # Requests per second; a guess to adjust with real traffic.
    throttling_rate_limit = 50
    # Short peaks may be twice as high.
    throttling_burst_limit = 100
  }
}

# Lambda refuses callers that are not named here.
resource "aws_lambda_permission" "api" {
  # The only right that is given.
  action = "lambda:InvokeFunction"
  # The function above.
  function_name = aws_lambda_function.api.function_name
  # The service that calls.
  principal = "apigateway.amazonaws.com"
  # Only this API, not every API Gateway in the world.
  source_arn = "${aws_apigatewayv2_api.api.execution_arn}/*/*"
}

# The address to call after `tofu apply`.
output "url" {
  # Callers still need IAM rights.
  value = aws_apigatewayv2_api.api.api_endpoint
}
