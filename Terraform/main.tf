terraform {
  backend "s3" {}

  required_providers {
    aws = {
      source = "hashicorp/aws"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# Allow browser-based EC2 Instance Connect.
data "aws_ip_ranges" "ec2_instance_connect" {
  services = ["EC2_INSTANCE_CONNECT"]
  regions  = [var.aws_region]
}

# Use the Ubuntu image from your existing configuration.
data "aws_ssm_parameter" "ubuntu_ami" {
  name = "/aws/service/canonical/ubuntu/server/26.04/stable/current/amd64/hvm/ebs-gp3/ami-id"
}

resource "aws_security_group" "server_sg" {
  name_prefix = "online-ticket-manager-"
  description = "Allow web access and EC2 Instance Connect"

  # Nginx serves the frontend and forwards API requests.
  ingress {
    description = "HTTP"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "EC2 Instance Connect"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = data.aws_ip_ranges.ec2_instance_connect.cidr_blocks
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_instance" "server" {
  ami                         = data.aws_ssm_parameter.ubuntu_ami.value
  instance_type               = var.instance_type
  associate_public_ip_address = true

  vpc_security_group_ids = [
    aws_security_group.server_sg.id
  ]

  # Prepare the server; GitHub uploads the tested application separately.
  user_data = file("${path.module}/startup.sh")

  # Application updates will be handled separately by CI/CD.
  user_data_replace_on_change = false

  root_block_device {
    volume_size = 20
    encrypted   = true
  }

  metadata_options {
    http_tokens = "required"
  }

  # A newer published AMI should not automatically replace the database host.
  lifecycle {
    ignore_changes = [ami]
  }

  tags = {
    Name = var.instance_name
  }
}

output "public_ip" {
  description = "Public IP of the application"
  value       = aws_instance.server.public_ip
}

output "application_url" {
  description = "Application address"
  value       = "http://${aws_instance.server.public_ip}"
}

output "instance_id" {
  value = aws_instance.server.id
}

output "security_group_id" {
  value = aws_security_group.server_sg.id
}

output "availability_zone" {
  value = aws_instance.server.availability_zone
}
