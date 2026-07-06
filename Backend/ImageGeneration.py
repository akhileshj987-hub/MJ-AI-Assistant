import asyncio
import os
import socket
import warnings
from pathlib import Path
from random import randint
from time import sleep

import requests
from dotenv import load_dotenv
from PIL import Image
from urllib.parse import quote
from urllib3.exceptions import InsecureRequestWarning

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "Data"
ENV_FILE = BASE_DIR / ".env"

MODEL = "black-forest-labs/FLUX.1-schnell"
API_URL = f"https://router.huggingface.co/hf-inference/models/{MODEL}"

load_dotenv(ENV_FILE)
HF_TOKEN = os.getenv("HuggingFaceAPIKey") or os.getenv("HF_TOKEN")

headers = {"Content-Type": "application/json"}
if HF_TOKEN:
    headers["Authorization"] = f"Bearer {HF_TOKEN}"


def clean_prompt(prompt):
    prompt = str(prompt or "").strip()
    for prefix in ("generate image of", "generate image", "generate", "draw"):
        if prompt.lower().startswith(prefix):
            return prompt[len(prefix):].strip(" .?!")
    return prompt.strip(" .?!")


def check_ready():
    try:
        socket.gethostbyname("router.huggingface.co")
    except socket.gaierror as e:
        try:
            socket.gethostbyname("image.pollinations.ai")
        except socket.gaierror:
            raise RuntimeError("Internet/DNS problem: cannot reach image services.") from e


def open_images(image_paths):
    for image_path in image_paths:
        print(f"Opening image: {image_path}")
        Image.open(image_path).show()
        sleep(0.5)


def request_image(payload):
    if not HF_TOKEN:
        prompt = payload["inputs"]
        seed = payload.get("parameters", {}).get("seed", randint(0, 1000000))
        return request_pollinations_image(prompt, seed)

    warnings.simplefilter("ignore", InsecureRequestWarning)
    response = requests.post(
        API_URL,
        headers=headers,
        json=payload,
        timeout=120,
        verify=False,
    )

    content_type = response.headers.get("content-type", "")
    if response.status_code == 402:
        prompt = payload["inputs"]
        seed = payload.get("parameters", {}).get("seed", randint(0, 1000000))
        return request_pollinations_image(prompt, seed)

    if response.status_code != 200:
        raise RuntimeError(f"Hugging Face error {response.status_code}: {response.text[:500]}")
    if "image" not in content_type:
        raise RuntimeError(f"Expected image but got {content_type}: {response.text[:500]}")

    return response.content


def request_pollinations_image(prompt, seed):
    encoded_prompt = quote(prompt)
    url = (
        f"https://image.pollinations.ai/prompt/{encoded_prompt}"
        f"?seed={seed}&width=1024&height=1024&nologo=true"
    )
    response = requests.get(url, timeout=120, verify=False)
    content_type = response.headers.get("content-type", "")

    if response.status_code != 200:
        raise RuntimeError(f"Pollinations error {response.status_code}: {response.text[:500]}")
    if "image" not in content_type:
        raise RuntimeError(f"Expected image but got {content_type}: {response.text[:500]}")

    return response.content


async def query(payload):
    return await asyncio.to_thread(request_image, payload)


async def generate_images(prompt, count=4):
    clean = clean_prompt(prompt)
    if not clean:
        raise RuntimeError("Image prompt is empty.")

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    tasks = []
    for _ in range(count):
        payload = {
            "inputs": f"{clean}, 4k quality, sharp, ultra detailed, high resolution",
            "parameters": {"seed": randint(0, 1000000)},
        }
        tasks.append(query(payload))

    image_bytes_list = await asyncio.gather(*tasks)

    safe_prompt = "".join(ch if ch.isalnum() else "_" for ch in clean).strip("_")[:60]
    image_paths = []
    for i, image_bytes in enumerate(image_bytes_list, start=1):
        image_path = DATA_DIR / f"{safe_prompt}_{i}.jpg"
        image_path.write_bytes(image_bytes)
        image_paths.append(image_path)
        print(f"Saved: {image_path}")

    return image_paths


def GenerateImages(prompt, open_after=True, count=4):
    check_ready()
    image_paths = asyncio.run(generate_images(prompt, count=count))
    if open_after:
        open_images(image_paths)
    return image_paths


if __name__ == "__main__":
    prompt = " ".join(os.sys.argv[1:]).strip()
    if not prompt:
        data_file = BASE_DIR / "Frontend" / "Files" / "ImageGeneration.data"
        if data_file.exists():
            prompt = data_file.read_text(encoding="utf-8").replace(", True", "").strip()
    prompt = prompt or "a futuristic sports car"
    GenerateImages(prompt)
