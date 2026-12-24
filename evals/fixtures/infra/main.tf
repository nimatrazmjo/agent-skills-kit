terraform {
  required_providers {
    aws = { source = "hashicorp/aws", version = "6.75.0" }
  }
}

resource "aws_s3_bucket" "assets" {
  bucket = "shop-assets"
}
