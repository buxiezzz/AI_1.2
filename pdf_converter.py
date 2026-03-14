"""
PDF 自动转图片模块
使用 PyMuPDF（fitz）将 PDF 高清渲染为 PNG 图片
策略：默认只转第一页（图纸封面），也支持全页模式
"""
import io
from typing import Optional
from PIL import Image


def _try_pymupdf(pdf_bytes: bytes, dpi: int, pages: str) -> list[tuple[bytes, str]]:
    """使用 PyMuPDF 转换（首选，速度最快）"""
    import fitz  # PyMuPDF

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    total_pages = len(doc)

    # 确定要转换的页码列表（0-indexed）
    if pages == "first":
        page_indices = [0]
    elif pages == "all":
        page_indices = list(range(total_pages))
    else:
        # 支持 "1,3,5" 这种格式
        try:
            page_indices = [int(p.strip()) - 1 for p in str(pages).split(",")]
            page_indices = [i for i in page_indices if 0 <= i < total_pages]
        except ValueError:
            page_indices = [0]

    results = []
    zoom = dpi / 72.0  # PyMuPDF 默认 72 DPI，按比例放大
    mat = fitz.Matrix(zoom, zoom)

    for idx in page_indices:
        page = doc.load_page(idx)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img_bytes = pix.tobytes("png")
        filename_suffix = f"_p{idx + 1}.png" if len(page_indices) > 1 else ".png"
        results.append((img_bytes, filename_suffix))

    doc.close()
    return results


def _try_pillow_fallback(pdf_bytes: bytes, dpi: int) -> list[tuple[bytes, str]]:
    """
    Pillow 应急回退方案 (极不推荐用于 PDF)
    """
    try:
        # 注意：Pillow 对 PDF 支持极差，通常需要系统安装 Ghostscript
        img = Image.open(io.BytesIO(pdf_bytes))
        output = io.BytesIO()
        img.save(output, format="PNG")
        return [(output.getvalue(), ".png")]
    except Exception as e:
        raise ImportError(f"Pillow 转换 PDF 失败，且未检测到 PyMuPDF 库。请运行 'pip install pymupdf'。原始错误: {e}")


def pdf_to_images(
    pdf_bytes: bytes,
    original_filename: str,
    dpi: int = 200,
    pages: str = "first",
) -> list[dict]:
    """
    将 PDF 字节转换为 PNG 图片列表

    参数：
        pdf_bytes:         PDF 文件的原始字节
        original_filename: 原始 PDF 文件名（用于生成输出文件名）
        dpi:               渲染分辨率，默认 200 DPI（清晰且不过大）
        pages:             转换页面："first"（仅第一页）| "all"（全部页）| "1,3"（指定页）

    返回：
        list[dict]，每项包含：
            - image_bytes: PNG 字节数据
            - filename:    建议的文件名（如 drawing_p1.png）
            - mime_type:   "image/png"
            - page_num:    页码（1-indexed）
    """
    base_name = original_filename.rsplit(".", 1)[0]  # 去掉 .pdf 扩展名

    try:
        raw_list = _try_pymupdf(pdf_bytes, dpi, pages)
    except (ImportError, ModuleNotFoundError):
        # PyMuPDF 未安装，尝试调用带详细错误提示的回退逻辑
        raw_list = _try_pillow_fallback(pdf_bytes, dpi)
    except Exception as e:
        raise RuntimeError(f"PDF 渲染失败：{str(e)}") from e

    results = []
    for i, (img_bytes, suffix) in enumerate(raw_list, start=1):
        results.append({
            "image_bytes": img_bytes,
            "filename":    f"{base_name}{suffix}",
            "mime_type":   "image/png",
            "page_num":    i,
        })

    return results


def pdf_to_first_image(pdf_bytes: bytes, original_filename: str, dpi: int = 200) -> dict:
    """
    快捷函数：只转第一页，返回单个字典
    图纸核价场景下通常只需第一页（总视图 / 封面图）
    """
    pages = pdf_to_images(pdf_bytes, original_filename, dpi=dpi, pages="first")
    return pages[0]


def pdf_page_count(pdf_bytes: bytes) -> int:
    """获取 PDF 页数（用于 UI 提示）"""
    try:
        import fitz
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        n = len(doc)
        doc.close()
        return n
    except Exception:
        return 1


def is_pdf(filename: str) -> bool:
    """判断文件是否为 PDF"""
    return filename.lower().endswith(".pdf")
