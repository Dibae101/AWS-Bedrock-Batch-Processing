import os
import boto3
import json
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize AWS Bedrock Runtime client (for real-time inference)
bedrock_runtime = boto3.client(
    service_name='bedrock-runtime',
    region_name=os.getenv("AWS_REGION", "us-east-1"),
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY")
)

print("=" * 70)
print("AWS Bedrock Standard Processing Demo")
print("=" * 70)
print(f"Region: {os.getenv('AWS_REGION', 'us-east-1')}")
print(f"Model: {os.getenv('BEDROCK_MODEL_ID')}")
print("=" * 70)

# Import prompts from separate file
from prompts import questions

print(f"\nProcessing {len(questions)} prompts...")

# Process each question
results = []
for i, question in enumerate(questions, 1):
    print(f"\n[{i}/{len(questions)}] Processing: {question[:50]}...")
    
    try:
        # Prepare request body based on model
        model_id = os.getenv("BEDROCK_MODEL_ID")
        
        if "claude" in model_id:
            # Claude format
            request_body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 1024,
                "messages": [
                    {
                        "role": "user",
                        "content": question
                    }
                ]
            }
        elif "llama" in model_id:
            # Llama format
            request_body = {
                "prompt": question,
                "max_gen_len": 1024,
                "temperature": 0.7,
                "top_p": 0.9
            }
        else:
            # Default format
            request_body = {
                "prompt": question,
                "max_tokens": 1024
            }
        
        # Invoke model
        response = bedrock_runtime.invoke_model(
            modelId=os.getenv("BEDROCK_MODEL_ID"),
            body=json.dumps(request_body)
        )
        
        # Parse response based on model
        response_body = json.loads(response['body'].read())
        
        if "claude" in model_id:
            answer = response_body['content'][0]['text']
        elif "llama" in model_id:
            answer = response_body['generation']
        else:
            answer = response_body.get('completion', response_body.get('generation', str(response_body)))
        
        results.append({
            "request_id": f"request-{i}",
            "status": "success",
            "question": question,
            "answer": answer,
            "model": os.getenv("BEDROCK_MODEL_ID"),
            "usage": response_body.get('usage', {})
        })
        
        print(f"✓ Completed")
        
    except Exception as e:
        print(f"✗ Error: {str(e)}")
        results.append({
            "request_id": f"request-{i}",
            "status": "error",
            "question": question,
            "error": str(e)
        })

# Save results
print("\n" + "=" * 70)
print("Saving results...")

# Save as JSON
json_file_name = f"bedrock_results_{datetime.now().strftime('%Y%m%d%H%M%S')}.json"
with open(json_file_name, 'w') as f:
    json.dump({
        "completed_at": datetime.now().isoformat(),
        "total_requests": len(results),
        "successful": sum(1 for r in results if r['status'] == 'success'),
        "failed": sum(1 for r in results if r['status'] == 'error'),
        "results": results
    }, f, indent=2)

print(f"✓ Results saved to {json_file_name}")

# Display results
print("\n" + "=" * 70)
print("RESULTS SUMMARY")
print("=" * 70)
for result in results:
    print(f"\n{result['request_id']}: {result['question'][:60]}...")
    if result['status'] == 'success':
        print(f"  ✓ {result['answer'][:200]}...")
        if 'usage' in result and result['usage']:
            print(f"  Tokens: {result['usage']}")
    else:
        print(f"  ✗ Error: {result['error']}")
print("=" * 70)

# Summary
successful = sum(1 for r in results if r['status'] == 'success')
print(f"\n✓ Completed: {successful}/{len(results)} requests successful")
print("=" * 70)
