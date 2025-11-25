# AWS Bedrock Batch Processing

Send multiple questions to AWS Bedrock using batch inference or standard API. Get up to 50% cost savings with batch mode. Supports Claude, Llama, Titan, and other Bedrock models.

## Features

- AWS Bedrock API integration (batch and standard modes)
- 50% cost savings with batch inference
- JSON output with usage statistics and progress tracking
- Modular `prompts.py` for easy question management
- Automated infrastructure deployment with CloudFormation
- Secure credential management with environment variables

## Prerequisites

- AWS Account with Bedrock access
- Python 3.9+ installed
- AWS CLI configured
- Boto3 library

## Installation

```bash
# Clone the repository
git clone https://github.com/Dibae101/azure-openai-batch-processing.git
cd azure-openai-batch-processing

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Configuration

### 1. Deploy Infrastructure

Deploy the CloudFormation stack to create S3 bucket, IAM roles, and permissions:

```bash
aws cloudformation create-stack \
  --stack-name bedrock-batch-processing \
  --template-body file://cloudformation-bedrock-batch.yaml \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-east-1
```

### 2. Get Configuration Values

After deployment completes, retrieve the stack outputs:

```bash
aws cloudformation describe-stacks \
  --stack-name bedrock-batch-processing \
  --region us-east-1 \
  --query 'Stacks[0].Outputs'
```

### 3. Create .env File

Copy the outputs to `.env`:

```env
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=us-east-1
BEDROCK_MODEL_ID=meta.llama3-1-8b-instruct-v1:0
BEDROCK_ROLE_ARN=arn:aws:iam::123456789:role/bedrock-role
S3_BUCKET_NAME=bedrock-batch-1234567890
```

**Available Models:**
- Claude: `anthropic.claude-3-sonnet-20240229-v1:0`
- Llama: `meta.llama3-1-8b-instruct-v1:0`
- Titan: `amazon.titan-text-express-v1`

### 4. Add Your Questions

Edit `prompts.py`:

```python
questions = [
    "Explain quantum computing in simple terms",
    "What are the benefits of serverless architecture?",
    "How does machine learning differ from deep learning?",
    # Add more questions...
]
```

## Usage

### Option 1: Standard Processing (Works Immediately)

Process requests in real-time without requiring batch approval:

```bash
python bedrock_standard_processor.py
```

**Output:**
```
======================================================================
AWS Bedrock Standard Processing Demo
======================================================================
Region: us-east-1
Model: meta.llama3-1-8b-instruct-v1:0
======================================================================

Processing 10 prompts...

[1/10] Processing: Explain quantum computing in simple terms...
Completed

[2/10] Processing: What are the benefits of serverless...
Completed

...

Results saved to bedrock_results_20251125123456.json
Completed: 10/10 requests successful
======================================================================
```

### Option 2: Batch Processing (Requires AWS Approval)

Submit batch job for 50% cost savings:

```bash
python bedrock_batch_processor.py
```

**If not approved, you'll see:**
```
ValidationException: Your account is not authorized to perform this action.
```

**To get batch access:**
1. Go to [AWS Support Console](https://console.aws.amazon.com/support/home)
2. Create a case requesting Bedrock batch inference access
3. Explain your use case
4. Wait for approval (typically 1-3 business days)


## Output Files

- `bedrock_batch_input.jsonl` - Input uploaded to S3 (batch mode)
- `bedrock_results_*.json` - Formatted responses with metadata
- `bedrock_results_*.jsonl` - Raw responses from S3 (batch mode)

## Cost Comparison

| Processing Type | Claude 3 Sonnet | Llama 3.1 8B | Savings |
|----------------|-----------------|--------------|---------|
| Standard       | $3.00/1M input  | $0.22/1M     | -       |
| Batch          | $1.50/1M input  | $0.11/1M     | 50%     |

*Example: 10,000 requests with 500 input tokens each = $22.50 savings with batch*

## Troubleshooting

**Error: "ValidationException: Your account is not authorized"**
- Solution: Request batch inference access via AWS Support

**Error: "SignatureDoesNotMatch"**
- Solution: Verify AWS credentials in `.env` file

**Error: "AccessDenied" on S3**
- Solution: Check IAM role has S3 permissions in CloudFormation

**Error: "ResourceNotFoundException" for model**
- Solution: Verify model ID is correct and available in your region

## Clean Up

To delete all AWS resources:

```bash
# Empty S3 bucket first
aws s3 rm s3://bedrock-batch-1234567890 --recursive

# Delete CloudFormation stack
aws cloudformation delete-stack \
  --stack-name bedrock-batch-processing \
  --region us-east-1
```


## Requirements

- Python 3.9+
- AWS account with Bedrock access
- S3 bucket for batch processing
- IAM role with Bedrock and S3 permissions

## Output

- `bedrock_batch_input.jsonl` - Input uploaded to S3
- `bedrock_results_*.json` - Formatted responses
- `bedrock_results_*.jsonl` - Raw responses from S3

## Files

- `bedrock_batch_processor.py` - Batch processing script
- `prompts.py` - Questions list
- `.env.bedrock.example` - Configuration template

## Documentation

- [AWS Bedrock Batch Inference](https://docs.aws.amazon.com/bedrock/latest/userguide/batch-inference.html)
- [Boto3 Bedrock Client](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/bedrock.html)
