import os
import time
import json
import argparse
import base64
import io
from PIL import Image
from dotenv import load_dotenv
from google import genai
from google.genai import types

def resize_and_crop(img_data, output_path, target_size=(3840, 2160)):
    """
    Resizes and center-crops an image (given as bytes) to the target size with high quality.
    """
    try:
        with Image.open(io.BytesIO(img_data)) as img:
            # Convert to RGB if necessary
            if img.mode in ('RGBA', 'P'):
                img = img.convert('RGB')

            width, height = img.size
            target_width, target_height = target_size
            
            src_aspect = width / height
            target_aspect = target_width / target_height

            if src_aspect > target_aspect:
                # Image is wider than target: resize based on height
                new_height = target_height
                new_width = int(width * (target_height / height))
            else:
                # Image is taller/narrower than target: resize based on width
                new_width = target_width
                new_height = int(height * (target_width / width))

            # High-quality resize
            img_resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

            # Center crop
            left = (new_width - target_width) / 2
            top = (new_height - target_height) / 2
            right = (new_width + target_width) / 2
            bottom = (new_height + target_height) / 2

            img_cropped = img_resized.crop((left, top, right, bottom))

            # Save with high quality
            img_cropped.save(output_path, quality=100, subsampling=0)
            print(f"Processed and Saved: {output_path}")

    except Exception as e:
        print(f"Error processing image for {output_path}: {e}")

def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description="Batch Image Generation with Nano Banana Pro")
    parser.add_argument("--input_dir", required=True, help="Directory containing input images")
    parser.add_argument("--output_dir", required=True, help="Directory to save output images")
    parser.add_argument("--prompt", default="Change this image to be a hand painted painting painted on a fabric. The texture of the fabric should be visible slightly. The brush strokes should be visible a little bit. Add vignetting and use muted colors.", help="Prompt to run on images")
    parser.add_argument("--api_key", default="DUMMY_KEY", help="Gemini API Key")
    
    args = parser.parse_args()
    
    # 1. Setup Client
    api_key = os.environ.get("GEMINI_API_KEY", args.api_key)
    if api_key == "DUMMY_KEY":
        print("Warning: Using DUMMY_KEY. Ensure you provide a valid key.")
    
    client = genai.Client(api_key=api_key)

    if not os.path.exists(args.output_dir):
        os.makedirs(args.output_dir)

    # 2. Upload Images
    image_files = [f for f in os.listdir(args.input_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp'))]
    image_files.sort() # Ensure consistent order
    
    if not image_files:
        print("No images found in input directory.")
        return

    print(f"Found {len(image_files)} images. Uploading to Gemini Files API...")
    
    uploaded_refs = []
    for img_file in image_files:
        file_path = os.path.join(args.input_dir, img_file)
        try:
            uploaded_file = client.files.upload(file=file_path)
            uploaded_refs.append((img_file, uploaded_file))
            print(f"Uploaded: {img_file} -> {uploaded_file.name}")
        except Exception as e:
            print(f"Failed to upload {img_file}: {e}")

    if not uploaded_refs:
        print("No files uploaded successfully.")
        return

    # 3. Create Batch Requests
    print("Creating batch job...")
    
    batch_requests = []
    for img_name, file_ref in uploaded_refs:
        # Construct the request as a dictionary
        # model = "gemini-3-pro-image-preview" (Nano Banana Pro)
        
        request = {
            "contents": [
                {
                    "parts": [
                        {"text": args.prompt},
                        {
                            "file_data": {
                                "file_uri": file_ref.uri,
                                "mime_type": file_ref.mime_type
                            }
                        }
                    ]
                }
            ],
            "config": {
                "response_modalities": ["TEXT", "IMAGE"],
                "image_config": {
                    "image_size": "2K"
                }
            }
        }
        batch_requests.append(request)

    # 4. Submit Batch
    try:
        batch_job = client.batches.create(
            model="gemini-3-pro-image-preview",
            src=batch_requests,
        )
        print(f"Batch job started: {batch_job.name}")
        print(f"Initial State: {batch_job.state}")
    except Exception as e:
        print(f"Failed to create batch job: {e}")
        return

    # 5. Poll for Completion
    print("Waiting for batch job to complete (this may take a while)...")
    while True:
        try:
            batch_job = client.batches.get(name=batch_job.name)
            state_str = str(batch_job.state)
            print(f"Status: {state_str} - {time.ctime()}")
            
            if "SUCCEEDED" in state_str:
                break
            elif any(x in state_str for x in ["FAILED", "CANCELLED", "EXPIRED"]):
                print(f"Batch job failed/cancelled/expired. Error: {batch_job.error}")
                return
            
            time.sleep(30)
        except Exception as e:
            print(f"Error polling batch status: {e}")
            time.sleep(30)

    # 6. Retrieve Results
    print("Job completed. Retrieving results...")
    try:
        if batch_job.dest and batch_job.dest.inlined_responses:
            print(f"Processing {len(batch_job.dest.inlined_responses)} inlined responses...")
            for i, inlined_resp in enumerate(batch_job.dest.inlined_responses):
                original_filename = uploaded_refs[i][0] if i < len(uploaded_refs) else f"unknown_{i}"
                base_name = os.path.splitext(original_filename)[0]
                
                # InlinedResponse usually has a 'response' field which is a GenerateContentResponse
                response = inlined_resp.response
                if response and response.candidates:
                    saved = False
                    for part in response.candidates[0].content.parts:
                        if part.inline_data:
                            img_data = part.inline_data.data
                            out_path = os.path.join(args.output_dir, f"{base_name}_processed.png")
                            resize_and_crop(img_data, out_path)
                            saved = True
                            break
                    if not saved:
                        print(f"No image found in response for {original_filename}")
                else:
                    print(f"No response/candidates for {original_filename}")

        elif batch_job.dest and batch_job.dest.file_name:
            output_file = batch_job.dest.file_name
            print(f"Downloading results from file: {output_file}")
            
            content_bytes = client.files.download(file=output_file)
            content_str = content_bytes.decode("utf-8")
            
            lines = content_str.splitlines()
            print(f"Processing {len(lines)} result lines...")

            for i, line in enumerate(lines):
                if not line.strip(): continue
                try:
                    item = json.loads(line)
                    # Use index 'i' if order is guaranteed, or use a key if we added one
                    # Usually order is preserved in batch outputs
                    original_filename = uploaded_refs[i][0] if i < len(uploaded_refs) else f"unknown_{i}"
                    base_name = os.path.splitext(original_filename)[0]
                    
                    if "response" in item:
                        # item['response'] is the same structure as GenerateContentResponse
                        response_data = item["response"]
                        candidates = response_data.get("candidates", [])
                        if candidates:
                            parts = candidates[0].get("content", {}).get("parts", [])
                            saved = False
                            for part in parts:
                                if "inline_data" in part:
                                    b64_data = part["inline_data"]["data"]
                                    img_data = base64.b64decode(b64_data)
                                    out_path = os.path.join(args.output_dir, f"{base_name}_processed.png")
                                    resize_and_crop(img_data, out_path)
                                    saved = True
                                    break
                            if not saved:
                                print(f"No image found in response for {original_filename}")
                    elif "error" in item:
                        print(f"Error in result for {original_filename}: {item['error']}")
                except Exception as e:
                    print(f"Error parsing result line {i}: {e}")
        else:
            print("No output found in batch job destination.")

    except Exception as e:
        print(f"Error retrieving/processing results: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
