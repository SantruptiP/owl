module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 20.0"

  cluster_name    = var.project_name
  cluster_version = var.cluster_version
  vpc_id          = var.vpc_id
  subnet_ids      = var.private_subnet_ids

  cluster_endpoint_public_access = true
  enable_irsa                    = false

  # Learner's Lab: reuse the pre-existing LabRole instead of creating new roles
  create_iam_role = false
  iam_role_arn    = var.lab_role_arn

  cluster_addons = {
    coredns    = { most_recent = true }
    kube-proxy = { most_recent = true }
    vpc-cni    = { most_recent = true }
  }

  eks_managed_node_groups = {
    cpu_nodes = {
      instance_types  = var.cpu_instance_types
      min_size        = var.cpu_min_size
      max_size        = var.cpu_max_size
      desired_size    = var.cpu_desired_size
      labels          = { role = "cpu-workload" }
      # Learner's Lab: reuse LabRole for node group as well
      create_iam_role = false
      iam_role_arn    = var.lab_role_arn
    }
  }

  tags = { Project = var.project_name }
}
