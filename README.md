# CloudCost AI — AWS FinOps & Cost Optimizer

An automated cloud cost-optimization dashboard built with **Python, AWS Boto3, Streamlit, Plotly, and Docker** to detect idle EC2 instances and unattached EBS volumes, helping engineering teams reduce cloud waste.

## Key Features
- **AWS Integration (Boto3):** Connects to AWS EC2 APIs to audit running instances and storage volumes.
- **Demo / Mock Fallback:** Runs out of the box with sample FinOps metrics—no live AWS bill required.
- **Automated Savings Calculation:** Identifies idle instances below a configurable CPU threshold and unattached EBS volumes.
- **Dockerized & CI/CD Ready:** Includes a production Dockerfile and GitHub Actions pipeline.

## Run Locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Run with Docker
```bash
docker build -t cloudcost-ai .
docker run -p 8501:8501 cloudcost-ai
```
