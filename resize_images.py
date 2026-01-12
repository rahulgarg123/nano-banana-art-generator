import os
import argparse
from PIL import Image

def resize_and_crop(image_path, output_path, target_size=(3840, 2160)):
    """
    Resizes and center-crops an image to the target size with high quality.
    """
    try:
        with Image.open(image_path) as img:
            # Convert to RGB if necessary (e.g. for RGBA pngs saved as jpeg)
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
            # Using quality=100 and subsampling=0 for best JPEG quality
            img_cropped.save(output_path, quality=100, subsampling=0)
            print(f"Processed: {os.path.basename(image_path)}")

    except Exception as e:
        print(f"Error processing {image_path}: {e}")

def main():
    parser = argparse.ArgumentParser(description="Resize and center-crop images to 3840x2160.")
    parser.add_argument("input_dir", help="Directory containing input images")
    parser.add_argument("output_dir", help="Directory to save processed images")
    
    args = parser.parse_args()

    if not os.path.exists(args.output_dir):
        os.makedirs(args.output_dir)

    valid_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'}

    for filename in os.listdir(args.input_dir):
        ext = os.path.splitext(filename)[1].lower()
        if ext in valid_extensions:
            input_path = os.path.join(args.input_dir, filename)
            output_path = os.path.join(args.output_dir, filename)
            resize_and_crop(input_path, output_path)

if __name__ == "__main__":
    main()
