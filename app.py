"""AI-Powered Image Generator - Flask Web App"""

import base64
import logging
import os
import threading
import time
import uuid
from io import BytesIO
from typing import Any, Dict, List, Optional

from flask import Flask, jsonify, render_template, request, send_from_directory
from flask_cors import CORS

from image_generator import ImageGenerator
from content_filter import ContentFilter
from watermark import Watermarker
from storage_manager import StorageManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__, template_folder="templates", static_folder="static")
CORS(app)

try:
    generator = ImageGenerator()
except Exception as exc:  # pragma: no cover
    logger.exception("Unable to initialize Stable Diffusion: %s", exc)
    raise

content_filter = ContentFilter()
watermarker = Watermarker()
storage_manager = StorageManager()
pipeline_lock = threading.Lock()


class JobManager:
    """Tracks generation jobs for progress polling."""

    def __init__(self) -> None:
        self.jobs: Dict[str, Dict[str, Any]] = {}
        self.lock = threading.Lock()

    def create(self, params: Dict[str, Any], estimated_time: float) -> str:
        job_id = str(uuid.uuid4())
        with self.lock:
            self.jobs[job_id] = {
                "status": "queued",
                "progress": 0,
                "message": "Job queued",
                "estimated_time": estimated_time,
                "params": params,
                "result": None,
                "error": None,
                "created_at": time.time(),
            }
        return job_id

    def update(self, job_id: str, **updates: Any) -> None:
        with self.lock:
            if job_id in self.jobs:
                self.jobs[job_id].update(updates)

    def complete(self, job_id: str, result: Dict[str, Any]) -> None:
        self.update(job_id, status="completed", progress=100, message="Completed", result=result)

    def fail(self, job_id: str, error: str) -> None:
        self.update(job_id, status="failed", message="Failed", error=error)

    def get(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self.lock:
            return self.jobs.get(job_id)


job_manager = JobManager()


def estimate_generation_time(num_images: int, steps: int, device: str) -> float:
    base = 5.0 if device == "cuda" else 15.0
    return round(base * (steps / 50.0) * num_images, 1)


def image_to_data_uri(image, fmt: str) -> str:
    buffer = BytesIO()
    export = image
    if fmt.upper() in {"JPEG", "JPG"} and image.mode == "RGBA":
        export = image.convert("RGB")
    export.save(buffer, format=fmt)
    encoded = base64.b64encode(buffer.getvalue()).decode("utf-8")
    return f"data:image/{fmt.lower()};base64,{encoded}"


def sanitize_path(path: str) -> Optional[str]:
    norm = os.path.normpath(path)
    if norm.startswith(".."):
        return None
    return norm.replace("\\", "/")


def prepare_recent_images(limit: int = 6) -> List[Dict[str, Any]]:
    prepared: List[Dict[str, Any]] = []
    for item in storage_manager.get_recent_images(limit=limit):
        filepath = item.get("filepath")
        if not filepath:
            continue
        relative_path = os.path.relpath(filepath, storage_manager.base_dir)
        safe_path = sanitize_path(relative_path)
        if safe_path is None:
            continue
        enriched = dict(item)
        enriched["download_path"] = safe_path
        prepared.append(enriched)
    return prepared


def run_generation_job(job_id: str) -> None:
    job = job_manager.get(job_id)
    if not job:
        return
    params = job["params"]

    try:
        job_manager.update(job_id, status="processing", progress=10, message="Enhancing prompt")
        enhanced_prompt = generator.enhance_prompt(params["prompt"], params["style"])

        job_manager.update(job_id, progress=35, message="Generating images")
        with pipeline_lock:
            images, generation_time = generator.generate(
                prompt=enhanced_prompt,
                negative_prompt=params["negative_prompt"],
                num_images=params["num_images"],
                num_inference_steps=params["num_inference_steps"],
                guidance_scale=params["guidance_scale"],
                height=params["height"],
                width=params["width"],
                seed=params["seed"],
            )

        if params["add_watermark"]:
            job_manager.update(job_id, progress=55, message="Applying watermark")
            images = [
                watermarker.add_watermark(img, position=params["watermark_position"])
                for img in images
            ]
        else:
            job_manager.update(job_id, progress=55, message="Finalizing images")

        job_manager.update(job_id, progress=80, message="Saving results")
        results = []
        for idx, img in enumerate(images):
            filename = params["custom_filename"]
            if filename and params["num_images"] > 1:
                name, ext = os.path.splitext(filename)
                filename = f"{name}_{idx + 1}{ext}"

            saved = storage_manager.save_image(
                image=img,
                prompt=params["prompt"],
                filename=filename,
                format=params["export_format"],
                negative_prompt=params["negative_prompt"],
                num_inference_steps=params["num_inference_steps"],
                guidance_scale=params["guidance_scale"],
                seed=params["seed"],
                style=params["style"],
                generation_time=generation_time,
            )
            relative_path = os.path.relpath(saved["image_path"], storage_manager.base_dir)
            safe_path = sanitize_path(relative_path)
            if safe_path is None:
                continue
            results.append(
                {
                    "index": idx + 1,
                    "filename": saved["filename"],
                    "download_url": f"/download/{safe_path}",
                    "preview": image_to_data_uri(img, params["export_format"]),
                }
            )

        payload = {
            "enhanced_prompt": enhanced_prompt,
            "generation_time": generation_time,
            "style": params["style"],
            "images": results,
            "device": generator.get_device_info(),
        }
        job_manager.complete(job_id, payload)
    except Exception as exc:  # pragma: no cover
        logger.exception("Job %s failed", job_id)
        job_manager.fail(job_id, str(exc))


def parse_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def parse_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def parse_seed(value: Any) -> Optional[int]:
    if value in (None, "", "null"):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


@app.route("/", methods=["GET"])
def index() -> str:
    device_info = generator.get_device_info()
    storage_stats = storage_manager.get_storage_stats()
    recent_images = prepare_recent_images(limit=8)
    return render_template(
        "index.html",
        device_info=device_info,
        storage_stats=storage_stats,
        recent_images=recent_images,
    )


@app.route("/initialize", methods=["POST"])
def initialize_model():
    try:
        info = generator.get_device_info()
        return jsonify({"status": "success", "device": info})
    except Exception as exc:  # pragma: no cover
        return jsonify({"status": "error", "message": str(exc)}), 500


@app.route("/generate", methods=["POST"])
def generate_endpoint():
    data = request.get_json(force=True)
    prompt = (data.get("prompt") or "").strip()
    negative_prompt = (data.get("negative_prompt") or data.get("negativePrompt") or "").strip()

    if not prompt:
        return jsonify({"status": "error", "message": "Prompt is required."}), 400

    is_safe, reason = content_filter.check_prompt(prompt)
    if not is_safe:
        return jsonify({"status": "blocked", "message": reason}), 400

    style = (data.get("style") or "photorealistic").lower()
    num_images = max(1, min(4, parse_int(data.get("num_images") or data.get("numImages"), 1)))
    num_inference_steps = max(
        20, min(100, parse_int(data.get("num_inference_steps") or data.get("numInferenceSteps"), 50))
    )
    guidance_scale = max(
        1.0,
        min(20.0, parse_float(data.get("guidance_scale") or data.get("guidanceScale"), 7.5)),
    )

    size = (data.get("image_size") or data.get("imageSize") or "512x512").lower()
    try:
        width, height = [int(part) for part in size.split("x")]
    except ValueError:
        width = height = 512

    seed = parse_seed(data.get("seed"))
    add_watermark = bool(data.get("add_watermark", data.get("addWatermark", True)))
    watermark_position = (
        data.get("watermark_position") or data.get("watermarkPosition") or "bottom-right"
    )
    export_format = (data.get("export_format") or data.get("exportFormat") or "PNG").upper()
    custom_filename = (data.get("custom_filename") or data.get("customFilename") or "").strip() or None

    params = {
        "prompt": prompt,
        "negative_prompt": negative_prompt,
        "style": style,
        "num_images": num_images,
        "num_inference_steps": num_inference_steps,
        "guidance_scale": guidance_scale,
        "height": height,
        "width": width,
        "seed": seed,
        "add_watermark": add_watermark,
        "watermark_position": watermark_position,
        "export_format": export_format,
        "custom_filename": custom_filename,
    }

    device = generator.get_device_info()["device"]
    estimated_time = estimate_generation_time(num_images, num_inference_steps, device)
    job_id = job_manager.create(params, estimated_time)
    threading.Thread(target=run_generation_job, args=(job_id,), daemon=True).start()

    return jsonify({"status": "queued", "job_id": job_id, "estimated_time": estimated_time})


@app.route("/progress/<job_id>", methods=["GET"])
def progress(job_id: str):
    job = job_manager.get(job_id)
    if not job:
        return jsonify({"status": "error", "message": "Job not found"}), 404
    return jsonify(
        {
            "status": job["status"],
            "progress": job["progress"],
            "message": job["message"],
            "estimated_time": job["estimated_time"],
            "error": job.get("error"),
        }
    )


@app.route("/result/<job_id>", methods=["GET"])
def result(job_id: str):
    job = job_manager.get(job_id)
    if not job:
        return jsonify({"status": "error", "message": "Job not found"}), 404
    if job["status"] == "completed":
        return jsonify({"status": "completed", **(job["result"] or {})})
    if job["status"] == "failed":
        return jsonify({"status": "failed", "error": job.get("error")}), 500
    return jsonify({"status": job["status"], "message": job["message"]}), 202


@app.route("/download/<path:filename>", methods=["GET"])
def download(filename: str):
    safe_path = sanitize_path(filename)
    if safe_path is None:
        return jsonify({"status": "error", "message": "Invalid file path"}), 400
    return send_from_directory(storage_manager.base_dir, safe_path)


@app.route("/guidelines", methods=["GET"])
def guidelines():
    path = os.path.join(os.path.dirname(__file__), "ETHICAL_GUIDELINES.md")
    return send_from_directory(os.path.dirname(path), os.path.basename(path), mimetype="text/markdown")


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
temp
