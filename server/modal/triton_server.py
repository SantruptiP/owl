"""
Modal deployment for Triton Inference Server (GPU).

Deploy:  modal serve server/modal/triton_server.py
Stop:    modal app stop owl-triton

After `modal serve` prints the public URL, copy it into server/k8s/dump.yaml
ConfigMap as TRITON_HTTP_ADDR.
"""

import subprocess
import time

import modal

# ---------------------------------------------------------------------------
# Image: Triton base + model baked in at build time (cached between deploys)
# ---------------------------------------------------------------------------
image = (
    modal.Image.from_registry("nvcr.io/nvidia/tritonserver:24.01-py3")
    .run_commands(
        "apt-get update -qq && apt-get install -y --no-install-recommends wget",
        "mkdir -p /models/yolov8s/1",
        "wget -q -O /models/yolov8s/1/model.onnx "
        "https://github.com/ultralytics/assets/releases/download/v8.1.0/yolov8s.onnx",
        # Write Triton model config — KIND_GPU uses the T4
        r"""cat > /models/yolov8s/config.pbtxt <<'EOF'
name: "yolov8s"
platform: "onnxruntime_onnx"
max_batch_size: 8
input [{
  name: "images"
  data_type: TYPE_FP32
  dims: [3, 640, 640]
}]
output [{
  name: "output0"
  data_type: TYPE_FP32
  dims: [84, 8400]
}]
dynamic_batching {
  preferred_batch_size: [4, 8]
  max_queue_delay_microseconds: 10000
}
instance_group [{
  count: 1
  kind: KIND_GPU
}]
EOF""",
    )
    .pip_install("httpx", "fastapi")
)

app = modal.App("owl-triton")


# ---------------------------------------------------------------------------
# Modal class: starts Triton on container launch, proxies HTTP V2 API
# ---------------------------------------------------------------------------
@app.cls(gpu="T4", keep_warm=1, image=image)
class TritonApp:
    @modal.enter()
    def start_triton(self):
        """Launch Triton server as a subprocess and wait until it is ready."""
        self.proc = subprocess.Popen(
            [
                "tritonserver",
                "--model-repository=/models",
                "--strict-model-config=true",
                "--allow-metrics=true",
                "--metrics-port=8002",
                "--log-verbose=0",
            ]
        )

        import httpx

        deadline = time.time() + 120
        while time.time() < deadline:
            try:
                r = httpx.get("http://localhost:8000/v2/health/ready", timeout=2)
                if r.status_code == 200:
                    print("Triton is ready")
                    return
            except Exception:
                pass
            time.sleep(1)

        raise RuntimeError("Triton did not become ready within 120 s")

    @modal.asgi_app()
    def web(self):
        """
        FastAPI ASGI proxy — transparently forwards all Triton HTTP V2 API
        requests (health checks, model ready, inference) to localhost:8000.
        """
        from fastapi import FastAPI, Request, Response
        import httpx

        fastapp = FastAPI()

        @fastapp.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
        async def proxy(path: str, request: Request) -> Response:
            url = f"http://localhost:8000/{path}"
            body = await request.body()
            # Strip headers that must not be forwarded to a local target
            headers = {
                k: v
                for k, v in request.headers.items()
                if k.lower() not in ("host", "content-length")
            }
            async with httpx.AsyncClient(timeout=60) as client:
                resp = await client.request(
                    method=request.method,
                    url=url,
                    headers=headers,
                    content=body,
                )
            return Response(
                content=resp.content,
                status_code=resp.status_code,
                headers=dict(resp.headers),
            )

        return fastapp
