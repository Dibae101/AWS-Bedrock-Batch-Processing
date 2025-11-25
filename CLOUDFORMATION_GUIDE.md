# CloudFormation Deployment Guide

## Deploy the Stack

### Option 1: AWS CLI
```bash
aws cloudformation create-stack \
  --stack-name bedrock-batch-processing \
  --template-body file://cloudformation-bedrock-batch.yaml \
  --capabilities CAPABILITY_NAMED_IAM \
  --parameters ParameterKey=BucketName,ParameterValue=my-bedrock-batch-bucket
```

### Option 2: AWS Console
1. Go to CloudFormation in AWS Console
2. Click "Create stack"
3. Upload `cloudformation-bedrock-batch.yaml`
4. Follow the wizard
5. Check "I acknowledge that AWS CloudFormation might create IAM resources"

## Get Output Values

After deployment completes, get your credentials:

```bash
aws cloudformation describe-stacks \
  --stack-name bedrock-batch-processing \
  --query 'Stacks[0].Outputs'
```

## Update .env File

Copy the outputs to your `.env` file:

```bash
AWS_ACCESS_KEY_ID=<from-outputs>
AWS_SECRET_ACCESS_KEY=<from-outputs>
AWS_REGION=<from-outputs>
BEDROCK_ROLE_ARN=<from-outputs>
S3_BUCKET_NAME=<from-outputs>
BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0
```

## Stack Resources

The CloudFormation stack creates:
- **S3 Bucket** - Stores batch input/output files (30-day lifecycle)
- **IAM Role** - Allows Bedrock to access S3
- **IAM User** - For script execution with programmatic access
- **Access Keys** - Credentials for the IAM user

## Clean Up

To delete all resources:

```bash
# Empty the S3 bucket first
aws s3 rm s3://my-bedrock-batch-bucket --recursive

# Delete the stack
aws cloudformation delete-stack --stack-name bedrock-batch-processing
```

## Security Notes

 **IMPORTANT:**
- Access keys are shown in CloudFormation outputs only once
- Store credentials securely (use AWS Secrets Manager in production)
- Never commit `.env` file to git
- Consider using IAM roles instead of access keys for EC2/Lambda

## Alternative: Use Existing Resources

If you already have S3 bucket and IAM setup, just update the `.env` file manually:

```env
AWS_ACCESS_KEY_ID=your-access-key-here
AWS_SECRET_ACCESS_KEY=your-secret-key-here
AWS_REGION=us-east-1
BEDROCK_MODEL_ID=anthropic.claude-3-sonnet-20240229-v1:0
BEDROCK_ROLE_ARN=arn:aws:iam::YOUR_ACCOUNT:role/YOUR_ROLE
S3_BUCKET_NAME=your-existing-bucket
```
