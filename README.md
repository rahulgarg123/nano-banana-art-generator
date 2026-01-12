# Frame TV Art Generator

This project automates the process of generating high-quality, 4K-ready art for Samsung Frame TVs (or similar displays) using Google's Gemini Batch API. It takes a directory of input images and transforms them into "hand-painted on fabric" style artwork, that look like realistic painting on Frame TV.

## Features

- **Batch Processing:** Uses the Gemini Batch API to process multiple images cost-effectively and efficiently.
- **Style Transfer:** Applies a specific prompt to transform images into muted, vignetted, hand-painted fabric art.
- **Smart Resizing:** Automatically resizes and center-crops generated images to **3840x2160 (4K)**, ensuring a perfect fit for 4K displays.
- **Configurable:** easy configuration via command-line arguments and environment variables.

## Prerequisites

- Python 3.8+
- A Google Cloud Project with the Gemini API enabled.
- A Gemini API Key.

## Setup

1.  **Clone the repository** (if applicable) or navigate to the project directory.

2.  **Create a virtual environment** (recommended):
    ```bash
    python3 -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure API Key:**
    Create a `.env` file in the root directory and add your API key:
    ```env
    GEMINI_API_KEY=your_actual_api_key_here
    ```

## Usage

### Batch Image Generation

To generate art from a folder of images:

```bash
python batch_image_gen.py --input_dir <path_to_input_images> --output_dir <path_to_output_folder>
```

**Optional Arguments:**
- `--prompt`: Override the default styling prompt.
- `--api_key`: Pass the API key directly (overrides `.env`).

**Example:**
```bash
python batch_image_gen.py --input_dir input_images --output_dir final_art
```

The script will:
1.  Upload images to the Gemini Files API.
2.  Submit a batch job to the `gemini-3-pro-image-preview` model.
3.  Wait for the job to complete (polling status).
4.  Download the results.
5.  Resize/Crop the output to 3840x2160 and save it to the output directory.

### Manual Image Resizing

If you have existing images you just want to crop/resize to 4K:

```bash
python resize_images.py <input_dir> <output_dir>
```

## Project Structure

- `batch_image_gen.py`: Main script for batch API interaction and processing.
- `resize_images.py`: Utility script for standalone image resizing.
- `requirements.txt`: Python dependencies.
- `input_images/`: Place your source images here.
- `final/`: Recommended directory for final outputs.

## Example

| Input | Output |
| :---: | :---: |
| ![Input](example/input.jpg) | ![Output](example/output.jpg) |