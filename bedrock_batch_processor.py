import os
import boto3
import json
import time
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize AWS clients
bedrock = boto3.client(
    service_name='bedrock',
    region_name=os.getenv("AWS_REGION", "us-east-1"),
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
)

s3 = boto3.client(
    service_name='s3',
    region_name=os.getenv("AWS_REGION", "us-east-1"),
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
)

print("=" * 70)
print("AWS Bedrock Batch Processing Demo")
print("=" * 70)
print(f"Region: {os.getenv('AWS_REGION', 'us-east-1')}")
print(f"Model: {os.getenv('BEDROCK_MODEL_ID')}")
print(f"S3 Bucket: {os.getenv('S3_BUCKET_NAME')}")
print("=" * 70)

# Step 1: Create batch input file
print("\nStep 1: Creating batch input file...")

# Import prompts from separate file
from prompts import questions

# Build batch requests for Bedrock format
batch_requests = []
for i, question in enumerate(questions, 1):
    batch_requests.append({
        "recordId": f"request-{i}",
        "modelInput": {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1024,
            "messages": [
                {
                    "role": "user",
                    "content": question
                }
            ]
        }
    })

# Write to JSONL file
batch_file_name = "bedrock_batch_input.jsonl"
with open(batch_file_name, 'w') as f:
    for request in batch_requests:
        f.write(json.dumps(request) + '\n')

print(f"Created {batch_file_name} with {len(batch_requests)} requests")

# Step 2: Upload to S3
print("\nStep 2: Uploading batch file to S3...")
try:
    bucket_name = os.getenv("S3_BUCKET_NAME")
    input_key = f"batch-input/{batch_file_name}"
    output_prefix = f"batch-output/{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    
    s3.upload_file(batch_file_name, bucket_name, input_key)
    print(f"✓ Uploaded to s3://{bucket_name}/{input_key}")
    
    # Step 3: Create batch job
    print("\nStep 3: Creating Bedrock batch job...")
    
    response = bedrock.create_model_invocation_job(
        roleArn=os.getenv("BEDROCK_ROLE_ARN"),
        modelId=os.getenv("BEDROCK_MODEL_ID"),
        jobName=f"batch-job-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
        inputDataConfig={
            "s3InputDataConfig": {
                "s3Uri": f"s3://{bucket_name}/{input_key}"
            }
        },
        outputDataConfig={
            "s3OutputDataConfig": {
                "s3Uri": f"s3://{bucket_name}/{output_prefix}"
            }
        }
    )
    
    job_arn = response['jobArn']
    print(f"✓ Batch job created")
    print(f"  Job ARN: {job_arn}")
    
    # Step 4: Monitor batch job progress
    print("\nStep 4: Monitoring batch job progress...")
    print("Will check status for up to 24 hours...")
    
    start_time = time.time()
    max_wait_time = 24 * 60 * 60  # 24 hours in seconds
    check_interval = 60  # Check every 60 seconds
    
    status = "InProgress"
    while status in ["InProgress", "Submitted"]:
        elapsed_time = time.time() - start_time
        
        # Check if 24 hours have passed
        if elapsed_time >= max_wait_time:
            print(f"\n24 hours elapsed. Job still in progress.")
            print(f"Job ARN: {job_arn}")
            print(f"Current status: {status}")
            print(f"Check status in AWS Console")
            break
        
        time.sleep(check_interval)
        
        job_details = bedrock.get_model_invocation_job(jobIdentifier=job_arn)
        status = job_details['status']
        
        hours_elapsed = int(elapsed_time // 3600)
        minutes_elapsed = int((elapsed_time % 3600) // 60)
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Status: {status} (Elapsed: {hours_elapsed}h {minutes_elapsed}m)")
        
        if 'inputDataConfig' in job_details:
            print(f"  Input records: {job_details.get('inputDataConfig', {}).get('s3InputDataConfig', {}).get('s3Uri', 'N/A')}")
    
    # Step 5: Retrieve results
    if status == "Completed":
        print(f"\nStep 5: Batch job completed successfully")
        print(f"Completed at: {job_details.get('endTime', 'N/A')}")
        
        # Download output files from S3
        print("\nDownloading results from S3...")
        
        # List all output files
        response = s3.list_objects_v2(
            Bucket=bucket_name,
            Prefix=output_prefix
        )
        
        results = []
        if 'Contents' in response:
            for obj in response['Contents']:
                if obj['Key'].endswith('.jsonl.out'):
                    print(f"  Downloading {obj['Key']}...")
                    
                    # Download file
                    local_file = f"bedrock_results_{datetime.now().strftime('%Y%m%d%H%M%S')}.jsonl"
                    s3.download_file(bucket_name, obj['Key'], local_file)
                    
                    # Parse results
                    with open(local_file, 'r') as f:
                        for line in f:
                            result = json.loads(line)
                            record_id = result.get('recordId', 'unknown')
                            
                            if 'modelOutput' in result:
                                content = result['modelOutput']['content'][0]['text']
                                results.append({
                                    "request_id": record_id,
                                    "status": "success",
                                    "answer": content,
                                    "model": result.get('modelId', 'unknown'),
                                    "usage": result.get('modelOutput', {}).get('usage', {})
                                })
                            else:
                                results.append({
                                    "request_id": record_id,
                                    "status": "error",
                                    "error": result.get('error', 'Unknown error')
                                })
                    
                    print(f"✓ JSONL results saved to {local_file}")
        
        # Save as pretty JSON
        if results:
            json_file_name = f"bedrock_results_{datetime.now().strftime('%Y%m%d%H%M%S')}.json"
            with open(json_file_name, 'w') as f:
                json.dump({
                    "job_arn": job_arn,
                    "completed_at": str(job_details.get('endTime', 'N/A')),
                    "total_requests": len(results),
                    "results": results
                }, f, indent=2)
            print(f"✓ JSON results saved to {json_file_name}")
            
            # Display results
            print("\n" + "=" * 70)
            print("BATCH RESULTS")
            print("=" * 70)
            for result in results:
                print(f"\n{result['request_id']}:")
                if result['status'] == 'success':
                    print(f"  {result['answer']}")
                else:
                    print(f"  Error: {result['error']}")
            print("=" * 70)
    
    elif status == "Failed":
        print(f"\nBatch job failed")
        print(f"Error: {job_details.get('message', 'Unknown error')}")
    else:
        print(f"\nBatch job status: {status}")

except Exception as e:
    print(f"\nError: {str(e)}")
    import traceback
    traceback.print_exc()

print("\nBatch processing complete!")
print("=" * 70)
