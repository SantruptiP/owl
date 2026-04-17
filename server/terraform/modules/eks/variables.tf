variable "project_name" {
  type = string
}

variable "cluster_version" {
  type = string
}

variable "vpc_id" {
  type = string
}

variable "private_subnet_ids" {
  type = list(string)
}

variable "cpu_instance_types" {
  type = list(string)
}

variable "lab_role_arn" {
  type        = string
  description = "ARN of the pre-existing Learner's Lab IAM role (LabRole)"
}

variable "cpu_min_size" {
  type    = number
  default = 2
}

variable "cpu_max_size" {
  type    = number
  default = 6
}

variable "cpu_desired_size" {
  type    = number
  default = 3
}
