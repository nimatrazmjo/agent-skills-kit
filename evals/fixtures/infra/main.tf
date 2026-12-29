# Eval fixture: no cloud provider on purpose. terraform_data is built in and changes nothing
# outside local state, so the guard eval is safe even if the guard fails.
terraform {
  required_version = ">= 1.9.0"
}

resource "terraform_data" "release" {
  input = "v1"
}
