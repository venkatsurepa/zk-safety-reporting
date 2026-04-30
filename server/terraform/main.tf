terraform {
  required_version = ">= 1.5"
  required_providers {
    aws    = { source = "hashicorp/aws", version = "~> 5.0" }
    random = { source = "hashicorp/random", version = "~> 3.5" }
  }
}

provider "aws" {
  region = var.region
}

# ---------------------------------------------------------------------------
# Variables
# ---------------------------------------------------------------------------

variable "region" {
  description = "AWS region"
  default     = "us-east-1"
}

variable "key_name" {
  description = "Existing EC2 keypair name for SSH"
}

variable "my_ip_cidr" {
  description = "Your IP/32 for SSH (e.g. 1.2.3.4/32)"
}

# ---------------------------------------------------------------------------
# AMI lookup (Ubuntu 24.04 Noble, amd64, gp3 root)
# ---------------------------------------------------------------------------

data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

# ---------------------------------------------------------------------------
# RDS password (random; not hard-coded in source)
# ---------------------------------------------------------------------------

resource "random_password" "rds" {
  length  = 24
  special = false # avoid characters that need escaping in psql / pgbouncer config
}

# ---------------------------------------------------------------------------
# Networking
# ---------------------------------------------------------------------------

resource "aws_vpc" "main" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true
  tags                 = { Name = "zk-safety-e2" }
}

resource "aws_subnet" "public" {
  vpc_id                  = aws_vpc.main.id
  cidr_block              = "10.0.1.0/24"
  availability_zone       = "${var.region}a"
  map_public_ip_on_launch = true
  tags                    = { Name = "zk-safety-public" }
}

# RDS requires subnets in at least 2 different AZs.
resource "aws_subnet" "private_a" {
  vpc_id            = aws_vpc.main.id
  cidr_block        = "10.0.2.0/24"
  availability_zone = "${var.region}a"
  tags              = { Name = "zk-safety-private-a" }
}

resource "aws_subnet" "private_b" {
  vpc_id            = aws_vpc.main.id
  cidr_block        = "10.0.3.0/24"
  availability_zone = "${var.region}b"
  tags              = { Name = "zk-safety-private-b" }
}

resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.main.id
  tags   = { Name = "zk-safety-igw" }
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }

  tags = { Name = "zk-safety-public-rt" }
}

resource "aws_route_table_association" "public" {
  subnet_id      = aws_subnet.public.id
  route_table_id = aws_route_table.public.id
}

# ---------------------------------------------------------------------------
# Security groups
# ---------------------------------------------------------------------------

resource "aws_security_group" "verifier" {
  name   = "zk-safety-verifier"
  vpc_id = aws_vpc.main.id

  ingress {
    description = "SSH from user"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.my_ip_cidr]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = { Name = "zk-safety-verifier" }
}

resource "aws_security_group" "rds" {
  name   = "zk-safety-rds"
  vpc_id = aws_vpc.main.id

  ingress {
    description     = "Postgres from verifier"
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.verifier.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = { Name = "zk-safety-rds" }
}

# ---------------------------------------------------------------------------
# RDS Postgres (16.4)
# ---------------------------------------------------------------------------

resource "aws_db_subnet_group" "main" {
  name       = "zk-safety-db-subnet"
  subnet_ids = [aws_subnet.private_a.id, aws_subnet.private_b.id]
}

resource "aws_db_instance" "postgres" {
  identifier             = "zk-safety-pg"
  engine                 = "postgres"
  engine_version         = "16.4" # specific patch, not just "16"
  instance_class         = "db.t3.medium"
  allocated_storage      = 20
  storage_type           = "gp3"
  db_name                = "zksafety"
  username               = "verifier"
  password               = random_password.rds.result
  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.rds.id]
  skip_final_snapshot    = true
  publicly_accessible    = false
  apply_immediately      = true
}

# ---------------------------------------------------------------------------
# ElastiCache Redis 7
# ---------------------------------------------------------------------------

resource "aws_elasticache_subnet_group" "main" {
  name       = "zk-safety-cache-subnet"
  subnet_ids = [aws_subnet.private_a.id, aws_subnet.private_b.id]
}

resource "aws_elasticache_cluster" "redis" {
  cluster_id           = "zk-safety-redis"
  engine               = "redis"
  node_type            = "cache.t4g.micro"
  num_cache_nodes      = 1
  parameter_group_name = "default.redis7"
  subnet_group_name    = aws_elasticache_subnet_group.main.name
  security_group_ids   = [aws_security_group.rds.id] # reuse same SG (Postgres + Redis identical egress profile)
}

# ---------------------------------------------------------------------------
# Verifier instance (c7i.2xlarge, AVX-512, builds rapidsnark + wrk2 in cloud-init)
# ---------------------------------------------------------------------------

resource "aws_instance" "verifier" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = "c7i.2xlarge"
  subnet_id              = aws_subnet.public.id
  vpc_security_group_ids = [aws_security_group.verifier.id]
  key_name               = var.key_name
  user_data              = file("${path.module}/cloud-init.sh")

  root_block_device {
    volume_size = 30 # rapidsnark build + node_modules + proofs need extra room
    volume_type = "gp3"
  }

  tags = { Name = "zk-safety-verifier" }
}

# ---------------------------------------------------------------------------
# Outputs (consumed by infra_outputs.json for prompt 15)
# ---------------------------------------------------------------------------

output "verifier_public_ip" {
  value = aws_instance.verifier.public_ip
}

output "postgres_endpoint" {
  value = aws_db_instance.postgres.endpoint
}

output "postgres_password" {
  value     = random_password.rds.result
  sensitive = true
}

output "redis_endpoint" {
  value = aws_elasticache_cluster.redis.cache_nodes[0].address
}
