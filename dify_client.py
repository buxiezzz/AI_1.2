"""
Dify API 客户端封装
支持：文件上传 + 工作流触发 + 结果轮询
"""
import time
import requests
from config import config


class DifyAPIError(Exception):
    """Dify API 调用异常"""
    pass


class DifyClient:
    """Dify Workflow API 封装客户端"""

    def __init__(self, api_key: str = None, base_url: str = None, timeout: int = None):
        self.api_key = api_key or config.DIFY_API_KEY
        self.base_url = (base_url or config.DIFY_BASE_URL).rstrip("/")
        self.timeout = timeout or config.API_TIMEOUT
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
        }

    def upload_file(self, file_bytes: bytes, filename: str, mime_type: str) -> str:
        """
        上传文件到 Dify，返回 file_id
        接口：POST /v1/files/upload
        """
        url = f"{self.base_url}/files/upload"
        files = {"file": (filename, file_bytes, mime_type)}
        data = {"user": "pricing-system"}

        resp = requests.post(
            url,
            headers=self.headers,
            files=files,
            data=data,
            timeout=self.timeout,
        )
        if resp.status_code not in (200, 201):
            raise DifyAPIError(
                f"文件上传失败 [{resp.status_code}]: {resp.text[:200]}"
            )
        result = resp.json()
        return result.get("id", "")

    def run_workflow(self, file_id: str = None, file_bytes: bytes = None,
                     filename: str = "", extra_inputs: dict = None) -> dict:
        """
        触发 Dify 工作流并等待结果（blocking 模式）
        接口：POST /v1/workflows/run
        返回解析后的输出字典
        """
        url = f"{self.base_url}/workflows/run"

        # 构造 inputs 输入
        inputs = extra_inputs.copy() if extra_inputs else {}

        # 若提供了 file_id，加入文件引用
        if file_id:
            inputs["drawing"] = {
                "transfer_method": "local_file",
                "upload_file_id": file_id,
                "type": "image",
            }

        payload = {
            "inputs": inputs,
            "response_mode": "blocking",
            "user": "pricing-system",
        }

        # 发起请求
        headers = {**self.headers, "Content-Type": "application/json"}
        resp = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=self.timeout,
        )

        if resp.status_code != 200:
            raise DifyAPIError(
                f"工作流调用失败 [{resp.status_code}]: {resp.text[:300]}"
            )

        data = resp.json()

        # 提取工作流输出
        outputs = data.get("data", {}).get("outputs", {})
        if not outputs:
            # 兼容不同 Dify 版本的响应结构
            outputs = data.get("outputs", data)

        return outputs

    def analyze_drawing(self, file_bytes: bytes, filename: str,
                        mime_type: str = "image/png",
                        pdf_dpi: int = 200,
                        pdf_pages: str = "first") -> dict:
        """
        完整流程：上传图纸 -> 触发核价工作流 -> 返回核价字典

        若上传的是 PDF，自动调用 pdf_converter 将其转为高清 PNG 后再发送给 Dify。
        参数：
            pdf_dpi:   PDF 渲染分辨率（默认 200 DPI，清晰够用）
            pdf_pages: 转换页面策略 "first" / "all" / "1,3"
        """
        from pdf_converter import is_pdf, pdf_to_first_image, pdf_to_images

        actual_bytes = file_bytes
        actual_filename = filename
        actual_mime = mime_type

        # ── PDF 自动转图片 ──────────────────────────────────────────────
        if is_pdf(filename):
            if pdf_pages == "first":
                # 只取第一页（最常见场景：图纸封面/总图）
                page_info = pdf_to_first_image(file_bytes, filename, dpi=pdf_dpi)
                actual_bytes    = page_info["image_bytes"]
                actual_filename = page_info["filename"]
                actual_mime     = page_info["mime_type"]
            else:
                # 多页模式：逐页上传并分别调用工作流，合并结果
                pages = pdf_to_images(file_bytes, filename, dpi=pdf_dpi, pages=pdf_pages)
                all_outputs = []
                for page_info in pages:
                    fid = self.upload_file(
                        page_info["image_bytes"],
                        page_info["filename"],
                        page_info["mime_type"],
                    )
                    out = self.run_workflow(file_id=fid, filename=page_info["filename"])
                    all_outputs.append(out)
                # 返回第一页核价为主结果，附带所有页数据
                result = all_outputs[0] if all_outputs else {}
                result["_all_pages"] = all_outputs
                return result
        # ───────────────────────────────────────────────────────────────

        # Step 1: 上传文件（图片或已转换的 PNG）
        file_id = self.upload_file(actual_bytes, actual_filename, actual_mime)

        # Step 2: 触发工作流
        result = self.run_workflow(file_id=file_id, filename=actual_filename)
        return result


# 全局客户端实例（使用配置文件中的设置）
dify_client = DifyClient()
