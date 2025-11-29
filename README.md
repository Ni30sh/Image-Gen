# AI-Powered Image Generator (Flask)

Generate high-quality images from natural-language prompts using Stable Diffusion v1.5, PyTorch, and a lightweight Flask + vanilla JS web interface. Everything runs locally (GPU preferred, CPU supported) and includes content filtering, watermarking, prompt engineering helpers, storage with metadata, and downloadable histories.

---

## 🔥 Highlights

- **Open-Source Only**: Stable Diffusion v1.5 via Hugging Face Diffusers (no paid APIs)
- **Modern UI**: Flask dashboard with async job queue, polling progress bar, ETA, enhanced prompts, recent gallery
- **Prompt Engineering**: Automatic style descriptors (photorealistic / artistic / cartoon) + negative prompt support
- **Safety Layer**: Keyword & regex filter blocks explicit, violent, or disallowed prompts
- **Transparency**: Watermarks (“AI Generated”), JSON metadata per image, ethical guidelines
- **Storage & Export**: Organized folders, PNG/JPEG output, download links, recent preview grid
- **Hardware Flexibility**: CUDA acceleration when available, CPU fallback for testing
- **Extensible API**: `/generate`, `/progress/<job_id>`, `/result/<job_id>`, `/download/<path>`, `/guidelines`, `/health`

---

## 📋 Requirements

| Category | Minimum |
|----------|---------|
| Python   | 3.8+ |
| Storage  | ~5 GB for model weights + space for outputs |
| GPU (recommended) | NVIDIA GPU w/ CUDA 11.8+, 4 GB VRAM (8 GB+ ideal) |
| CPU (fallback) | 4 cores / 8 GB RAM (expect multi-minute generations) |

---

## ⚙️ Setup

```bash
# 1) Get the code
git clone <repo-url>
cd "Image Gen"

# 2) Create & activate a virtual environment (recommended)
python -m venv myenv
# Windows
myenv\Scripts\activate
# macOS/Linux
source myenv/bin/activate

# 3) Install dependencies
pip install -r requirements.txt

# 4) (Optional) Install CUDA-enabled PyTorch
# Visit https://pytorch.org/get-started/locally/ for the exact command

## 🧯 GPU setup (optional, improves speed)

1. Confirm an NVIDIA GPU and CUDA driver are installed (run `nvidia-smi` to check visibility).
2. Install the CUDA build of PyTorch/vision that matches your driver. On Windows with CUDA 12.1, for example:

  ```bash
  pip install --upgrade "torch>=2.0" torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
  ```

3. Ensure `accelerate` is installed (already listed in `requirements.txt`) if you want CPU offload or advanced schedulers.
4. Verify that CUDA is available before running the app:

  ```bash
  python -c "import torch; print('CUDA available:', torch.cuda.is_available()); print('Device:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU only')"
  ```

5. Re-run `python verify_setup.py` and confirm the CUDA device info is listed under the PyTorch check.

# 5) Verify
python verify_setup.py
```

---

## ▶️ Run the App

```bash
python app.py
# or use helper scripts:
run.bat   # Windows
./run.sh  # macOS/Linux
```

Open your browser at **http://127.0.0.1:5000**.

---

## 🕹️ How to Use

1. **Initialize (optional)**: Click “Initialize Model” to warm up the pipeline and view device info.
2. **Prompt Form**:
   - Prompt + optional negative prompt
   - Number of images (1–4)
   - Style (photorealistic / artistic / cartoon)
   - Inference steps (20–100), guidance scale (1–20)
   - Image size presets, seed, custom filename
   - Export format (PNG/JPEG), watermark toggle + position
3. **Generate**: The backend enqueues a job, returns a `job_id`, and the UI polls `/progress/<job_id>` for live updates + ETA.
4. **Results**: View enhanced prompt, final runtime, inline previews, download links, updated storage stats, and refreshed recent gallery.
5. **Metadata**: Every image automatically stores a `*_metadata.json` describing prompt, negative prompt, style, steps, guidance, seed, size, and timestamp.

---

## 🧠 Prompt Engineering Tips

- **Structure**: `[subject], [style], [quality], [composition], [lighting], [mood]`
- **Quality boosters**: “ultra-detailed”, “8K”, “masterpiece”, “professional studio lighting”
- **Photography cues**: “35mm photo”, “macro shot”, “cinematic lighting”, “bokeh”
- **Art cues**: “oil painting”, “digital art”, “concept art”, “impressionist”
- **Cartoon cues**: “cel-shaded”, “clean line art”, “vibrant palette”
- **Negative prompts**: “blurry, low quality, distorted, extra limbs, watermark”

The backend automatically appends descriptors per style, but you can override/add extra descriptors for fine control.

---

## 🌐 REST Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| `GET` | `/` | Render the dashboard |
| `POST` | `/initialize` | Force-load Stable Diffusion, return device info |
| `POST` | `/generate` | Queue a generation job (JSON payload mirrors the UI form) |
| `GET` | `/progress/<job_id>` | Poll job state (`queued`, `processing`, `completed`, `failed`) |
| `GET` | `/result/<job_id>` | Final payload with enhanced prompt, runtime, images, device info |
| `GET` | `/download/<path>` | Stream stored images |
| `GET` | `/guidelines` | Ethical use Markdown |
| `GET` | `/health` | Basic health-check |

See `static/js/app.js` for an example client implementation.

---

## 📂 Project Layout

```
Image Gen/
├── app.py                 # Flask app, async job manager, API routes
├── image_generator.py     # Stable Diffusion wrapper (diffusers + torch)
├── content_filter.py      # Prompt safety rules
├── watermark.py           # Watermark drawing utilities
├── storage_manager.py     # Image + metadata persistence
├── static/
│   ├── css/style.css      # UI styles
│   └── js/app.js          # Front-end logic (fetch, polling, rendering)
├── templates/
│   ├── base.html          # Layout
│   └── index.html         # Dashboard content
├── generated_images/      # Auto-created output folders
├── requirements.txt       # Python dependencies
├── verify_setup.py        # Quick dependency check
├── run.bat / run.sh       # Helper scripts
├── README.md              # This file
├── PROJECT_SUMMARY.md     # Requirement checklist
├── RESEARCH_NOTES.md      # GAN/diffusion/prompt research
└── ETHICAL_GUIDELINES.md  # Responsible use guide
```

---

## 🛠️ Troubleshooting

| Issue | Fix |
|-------|-----|
| `No module named 'diffusers'` | Activate venv, `pip install -r requirements.txt` |
| Slow first run / hangs | Model download (~4 GB) happens once; keep terminal open |
| CUDA out of memory | Reduce resolution, fewer images/steps, close other GPU apps |
| CPU extremely slow | Expected; reduce steps (20–30) for drafts or use GPU |
| Prompt blocked | Content filter caught a disallowed term; rephrase |
| `flask` command missing | Use `python app.py` or reinstall requirements |

Run `python verify_setup.py` whenever you need to confirm dependencies + CUDA state.

---

## 🔒 Ethical & Safe Use

- Watermarks and metadata promote transparency
- Content filter blocks explicit/violent/hate prompts (see `content_filter.py`)
- `/guidelines` + `ETHICAL_GUIDELINES.md` describe responsible use:
  - No deepfakes of real people without consent
  - No harmful, hateful, or illegal content
  - Respect copyright and privacy
  - Always disclose AI-generated content

---

## 📊 Performance Snapshot (50 steps, Stable Diffusion v1.5)

| Hardware | 512×512 | 768×768 |
|----------|---------|---------|
| RTX 3060 12 GB | ~12 s | ~22 s |
| RTX 4090 | ~6 s | ~12 s |
| CPU (i7-10700K) | 5–8 min | 10–15 min |

Times vary with seed, number of images, and guidance scale. The progress bar displays empirical estimates and the UI reports the actual runtime afterward.

---

## 🙏 Credits

- **Stability AI / RunwayML** – Stable Diffusion weights (`runwayml/stable-diffusion-v1-5`)
- **Hugging Face** – Diffusers library + model hosting
- **PyTorch** – ML runtime
- **Flask** – Web framework

---

## 📧 Need Help?

1. Read this README + `PROJECT_SUMMARY.md`
2. Check console logs for stack traces
3. Rerun `verify_setup.py`
4. Confirm the virtual environment is activated before running commands

For ethical/usage questions, see `ETHICAL_GUIDELINES.md` and the in-app reminders. Use responsibly and have fun creating! 🎨




