terraform {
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
  ami           = data.aws_ssm_parameter.ubuntu_ami.value
  instance_type = var.instance_type

  vpc_security_group_ids = [
    aws_security_group.server_sg.id
  ]

  # Insert the repository URL into the startup script.
  user_data = templatefile("${path.module}/startup.sh", {
    repository_url = var.repository_url
  })

  # Application updates will be handled separately by CI/CD.
  user_data_replace_on_change = false

  root_block_device {
    volume_size = 20
    encrypted   = true
  }

  metadata_options {
    http_tokens = "required"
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