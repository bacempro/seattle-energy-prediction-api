# Deployment — Docker image → AWS ECR → EC2

Generic deployment recipe used to serve the BentoML API on AWS. Replace the
placeholders with your own values; no real account IDs, IPs, or keys are stored here.

Placeholders:
- `<AWS_ACCOUNT_ID>` — your 12-digit AWS account ID
- `<REGION>` — e.g. `eu-north-1`
- `<ECR_URI>` — `<AWS_ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com`
- `<EC2_PUBLIC_IP>` — public IP/DNS of the EC2 instance
- `<KEY>.pem` — your EC2 SSH private key (never commit it)

## 1. Tag and push the image to ECR

```bash
docker tag seattle_energy_service:<TAG> <ECR_URI>/seattle-energy-api:latest

aws ecr get-login-password --region <REGION> \
  | docker login --username AWS --password-stdin <ECR_URI>

docker push <ECR_URI>/seattle-energy-api:latest
```

## 2. On the EC2 instance

```bash
ssh -i <KEY>.pem ubuntu@<EC2_PUBLIC_IP>

aws ecr get-login-password --region <REGION> \
  | docker login --username AWS --password-stdin <ECR_URI>

docker pull <ECR_URI>/seattle-energy-api:latest

docker run -d --restart unless-stopped --name seattle-energy-api \
  -p 80:3000 <ECR_URI>/seattle-energy-api:latest serve
```

The API is then reachable at `http://<EC2_PUBLIC_IP>/`.

> Security note: the EC2 SSH key (`*.pem`) and your AWS identifiers must stay out of
> version control — they are gitignored in this repo.
