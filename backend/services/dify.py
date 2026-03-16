import time
import requests
from core.config import settings

class DifyAPIError(Exception):
    pass

class DifyClient:
    def __init__(self, api_key: str = None, base_url: str = None, timeout: int = None):
        self.api_key = api_key or settings.DIFY_API_KEY
        self.base_url = (base_url or settings.DIFY_BASE_URL).rstrip("/")
        self.timeout = timeout or settings.API_TIMEOUT
        self.headers = {"Authorization": f"Bearer {self.api_key}"}

    def upload_file(self, file_bytes: bytes, filename: str, mime_type: str) -> str:
        url = f"{self.base_url}/files/upload"
        files = {"file": (filename, file_bytes, mime_type)}
        data = {"user": "pricing-system"}
        resp = requests.post(url, headers=self.headers, files=files, data=data, timeout=self.timeout)
        if resp.status_code not in (200, 201):
            raise DifyAPIError(f"文件上传失败 [{resp.status_code}]: {resp.text[:200]}")
        return resp.json().get("id", "")

    def run_workflow(self, file_id: str = None, extra_inputs: dict = None) -> dict:
        url = f"{self.base_url}/workflows/run"
        inputs = extra_inputs.copy() if extra_inputs else {}
        if file_id:
            inputs["drawing"] = {"transfer_method": "local_file", "upload_file_id": file_id, "type": "image"}
        payload = {"inputs": inputs, "response_mode": "blocking", "user": "pricing-system"}
        headers = {**self.headers, "Content-Type": "application/json"}
        resp = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
        if resp.status_code != 200:
            raise DifyAPIError(f"工作流调用失败 [{resp.status_code}]: {resp.text[:300]}")
        data = resp.json()
        return data.get("data", {}).get("outputs", {})

    def analyze_drawing(self, file_bytes: bytes, filename: str, mime_type: str = "image/png", pdf_dpi: int = 200, pdf_pages: str = "first") -> dict:
        from services.pdf import is_pdf, pdf_to_first_image, pdf_to_images
        actual_bytes = file_bytes
        actual_filename = filename
        actual_mime = mime_type

        # PDF 转换
        if is_pdf(filename):
            if pdf_pages == "first":
                page = pdf_to_first_image(file_bytes, filename, dpi=pdf_dpi)
                actual_bytes, actual_filename, actual_mime = page["image_bytes"], page["filename"], page["mime_type"]
            else:
                pages = pdf_to_images(file_bytes, filename, dpi=pdf_dpi, pages=pdf_pages)
                all_outputs = []
                for p in pages:
                    fid = self.upload_file(p["image_bytes"], p["filename"], p["mime_type"])
                    out = self.run_workflow(file_id=fid)
                    all_outputs.append(out)
                result = all_outputs[0] if all_outputs else {}
                result["_all_pages"] = all_outputs
                return result

        file_id = self.upload_file(actual_bytes, actual_filename, actual_mime)
        return self.run_workflow(file_id=file_id)

dify_client = DifyClient()
