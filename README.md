# AI Studio Pro Web (local)

A local browser UI for ComfyUI. It does not include model weights or a ready-made Wan workflow. The app sends your exported ComfyUI API workflow to your local ComfyUI server, polls job history, and downloads generated outputs.

## Requirements
- Windows 10/11
- NVIDIA RTX 3050 6GB (use low-VRAM / quantized workflows; results and speed vary)
- Preferably 32GB system RAM and substantial free disk space for models
- ComfyUI installed and running at `http://127.0.0.1:8188`

## Setup
1. Install and launch ComfyUI. Use a low-VRAM Wan workflow; a community Wan 2.1 GGUF workflow reports a 4GB VRAM target, but check its required nodes and model files before installing.
2. In ComfyUI, load a working text-to-video workflow and use **Save (API Format)** / **Export (API)**. Save it here as `workflow_api_t2v.json`. For image-to-video, export a separate I2V workflow as `workflow_api_i2v.json`.
3. Copy `workflow_config.json.example` to `workflow_config.json`. Edit node IDs and input names to match your exported workflow. The positive/negative text node IDs and seed node ID must match the workflow. For image-to-video, set the image loader node ID and its input field. The app selects `workflow_api_t2v.json` or `workflow_api_i2v.json` according to the selected tab (and falls back to `workflow_api.json`). The starter config is only an example: update node IDs and fields separately for each workflow if their graphs differ.
4. Double-click `start_windows.bat`. Open `http://127.0.0.1:5000`.

## RTX 3050 6GB tips
- Start with a low-VRAM, GGUF-quantized workflow and a small resolution / short frame count.
- Enable model-specific CPU offload / tiled VAE options where supported.
- Close games, browsers with GPU-heavy tabs, and other GPU workloads.
- 1080p/4K output should be treated as an upscale/export step, not native generation on this GPU.
- Generation can be slow and may fail if the selected model/workflow exceeds VRAM or system RAM.

## Important
- This is a local web app, not a cloud service. It is free to run apart from electricity, hardware, and internet used to download models.
- Do not expose Flask or ComfyUI ports to the public internet. This starter has no user accounts, authentication, or multi-user isolation.
- It does not claim unlimited free cloud generation. The model and workflow are installed separately by you.
