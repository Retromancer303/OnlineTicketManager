variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "instance_name" {
  description = "Name of the EC2 instance"
  type        = string
  default     = "OnlineTicketManager"
}

variable "instance_type" {
  description = "EC2 instance type"
  type        = string
  default     = "t2.micro"
}

variable "repository_url" {
  description = "Public GitHub HTTPS URL containing backend and frontend folders"
  type        = string

  # Restrict the URL format because it is inserted into the startup script.
  validation {
    condition = can(regex(
      "^https://github\\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(\\.git)?$",
      var.repository_url
    ))
    error_message = "Enter a public GitHub repository HTTPS URL."
  }
}