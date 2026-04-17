terraform {
  backend "s3" {
    bucket = "owl-tfstate-REPLACE_WITH_ACCOUNT_ID"
    key    = "owl/terraform.tfstate"
    region = "us-east-1"
  }
}
