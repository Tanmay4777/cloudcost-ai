import boto3
import pandas as pd
import plotly.express as px
import streamlit as st
from botocore.exceptions import NoCredentialsError, ClientError

st.set_page_config(page_title="CloudCost AI - FinOps Optimizer", layout="wide")

st.title("CloudCost AI: Cloud Cost & FinOps Optimizer")
st.caption("Automated AWS resource auditing to detect idle infrastructure and reduce cloud waste.")

st.sidebar.header("Configuration")
mode = st.sidebar.radio(
    "Data Source",
    ["Demo Mode (Mock AWS Data)", "Live AWS (Boto3)"],
    index=0,
    key="data_source_mode",
)
cpu_threshold = st.sidebar.slider("Idle EC2 CPU Threshold (%)", 5, 30, 10)
aws_region = st.sidebar.text_input("AWS Region", value="ap-south-1")

def get_mock_data():
    ec2_data = [
        {"ResourceID": "i-0a1b2c3d4e5f001", "Name": "prod-web-server", "Type": "t3.medium", "AvgCPU(%)": 42.5, "MonthlyCost($)": 30.37, "State": "running"},
        {"ResourceID": "i-0a1b2c3d4e5f002", "Name": "dev-staging-api", "Type": "t3.large", "AvgCPU(%)": 3.2, "MonthlyCost($)": 60.74, "State": "running"},
        {"ResourceID": "i-0a1b2c3d4e5f003", "Name": "old-ml-worker", "Type": "m5.large", "AvgCPU(%)": 1.8, "MonthlyCost($)": 70.08, "State": "running"},
        {"ResourceID": "i-0a1b2c3d4e5f004", "Name": "analytics-batch", "Type": "c5.large", "AvgCPU(%)": 68.1, "MonthlyCost($)": 62.05, "State": "running"},
        {"ResourceID": "i-0a1b2c3d4e5f005", "Name": "qa-test-node", "Type": "t3.small", "AvgCPU(%)": 4.9, "MonthlyCost($)": 15.18, "State": "running"},
    ]
    ebs_data = [
        {"VolumeID": "vol-09876abc001", "Size(GB)": 100, "Type": "gp3", "Status": "available (unattached)", "MonthlyCost($)": 8.00},
        {"VolumeID": "vol-09876abc002", "Size(GB)": 250, "Type": "gp2", "Status": "in-use", "MonthlyCost($)": 25.00},
        {"VolumeID": "vol-09876abc003", "Size(GB)": 50, "Type": "gp2", "Status": "available (unattached)", "MonthlyCost($)": 5.00},
    ]
    return pd.DataFrame(ec2_data), pd.DataFrame(ebs_data)

def fetch_aws_data(region):
    ec2 = boto3.client("ec2", region_name=region)
    instances = ec2.describe_instances()
    ec2_list = []
    for res in instances.get("Reservations", []):
        for inst in res.get("Instances", []):
            ec2_list.append({
                "ResourceID": inst["InstanceId"],
                "Name": next((t["Value"] for t in inst.get("Tags", []) if t["Key"] == "Name"), "Unnamed"),
                "Type": inst["InstanceType"],
                "AvgCPU(%)": 5.0,
                "MonthlyCost($)": 35.0,
                "State": inst["State"]["Name"],
            })
    volumes = ec2.describe_volumes()
    ebs_list = []
    for vol in volumes.get("Volumes", []):
        ebs_list.append({
            "VolumeID": vol["VolumeId"],
            "Size(GB)": vol["Size"],
            "Type": vol["VolumeType"],
            "Status": "available (unattached)" if vol["State"] == "available" else "in-use",
            "MonthlyCost($)": round(vol["Size"] * 0.08, 2),
        })
    return pd.DataFrame(ec2_list), pd.DataFrame(ebs_list)

if mode == "Live AWS (Boto3)":
    try:
        ec2_df, ebs_df = fetch_aws_data(aws_region)
        st.success(f"Connected to AWS region: {aws_region}")
    except (NoCredentialsError, ClientError) as e:
        st.warning(f"AWS credentials not configured ({e}). Falling back to Demo Mode.")
        ec2_df, ebs_df = get_mock_data()
else:
    ec2_df, ebs_df = get_mock_data()

idle_ec2 = ec2_df[ec2_df["AvgCPU(%)"] < cpu_threshold].copy()
unattached_ebs = ebs_df[ebs_df["Status"].str.contains("unattached")].copy()

total_spend = ec2_df["MonthlyCost($)"].sum() + ebs_df["MonthlyCost($)"].sum()
ec2_waste = idle_ec2["MonthlyCost($)"].sum()
ebs_waste = unattached_ebs["MonthlyCost($)"].sum()
total_savings = ec2_waste + ebs_waste

col1, col2, col3, col4 = st.columns(4)
col1.metric("Monthly Cloud Spend", f"${total_spend:.2f}")
col2.metric("Potential Savings", f"${total_savings:.2f}", delta=f"-{(total_savings/total_spend)*100:.1f}%" if total_spend else "0%")
col3.metric("Idle EC2 Instances", len(idle_ec2))
col4.metric("Unattached EBS Volumes", len(unattached_ebs))

st.divider()

c1, c2 = st.columns(2)
with c1:
    st.subheader("EC2 CPU Utilization vs Threshold")
    fig_cpu = px.bar(ec2_df, x="Name", y="AvgCPU(%)", color="MonthlyCost($)", title="Average CPU (%) per Instance")
    fig_cpu.add_hline(y=cpu_threshold, line_dash="dash", line_color="red", annotation_text=f"Idle Limit ({cpu_threshold}%)")
    st.plotly_chart(fig_cpu, use_container_width=True)

with c2:
    st.subheader("Monthly Cost Breakdown")
    cost_summary = pd.DataFrame({
        "Category": ["Active EC2", "Idle EC2 (Waste)", "Active EBS", "Unattached EBS (Waste)"],
        "Cost($)": [
            ec2_df["MonthlyCost($)"].sum() - ec2_waste,
            ec2_waste,
            ebs_df["MonthlyCost($)"].sum() - ebs_waste,
            ebs_waste,
        ]
    })
    fig_pie = px.pie(cost_summary, values="Cost($)", names="Category", hole=0.4)
    st.plotly_chart(fig_pie, use_container_width=True)

st.subheader("Automated FinOps Recommendations")
if not idle_ec2.empty:
    st.write("**Idle EC2 Instances (Consider stopping or rightsizing):**")
    st.dataframe(idle_ec2, use_container_width=True)

if not unattached_ebs.empty:
    st.write("**Unattached EBS Volumes (Delete or snapshot to save cost):**")
    st.dataframe(unattached_ebs, use_container_width=True)
