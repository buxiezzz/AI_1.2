"""
PDF 自动转图片模块
使用 PyMuPDF（fitz）将 PDF 高清渲染为 PNG 图片
策略：默认只转第一页（图纸封面），也支持全页模式
"""
import io
from PIL import Image

def _try_pymupdf(pdf_bytes: bytes, dpi: int, pages: str) -> list[tuple[bytes, str]]:
    import fitz  # PyMuPDF
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    total_pages = len(doc)

    if pages == "first":
        page_indices = [0]
    elif pages == "all":
        page_indices = list(range(total_pages))
    else:
        try:
            page_indices = [int(p.strip()) - 1 for p in str(pages).split(",")]
            page_indices = [i for i in page_indices if 0 <= i < total_pages]
        except ValueError:
            page_indices = [0]

    results = []
    zoom = dpi / 72.0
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
    try:
        img = Image.open(io.BytesIO(pdf_bytes))
        output = io.BytesIO()
        img.save(output, format="PNG")
        return [(output.getvalue(), ".png")]
    except Exception as e:
        raise ImportError(f"Pillow 转换 PDF 失败，且未检测到 PyMuPDF 库。请运行 'pip install pymupdf'。原始错误: {e}")

def pdf_to_images(pdf_bytes: bytes, original_filename: str, dpi: int = 200, pages: str = "first") -> list[dict]:
    base_name = original_filename.rsplit(".", 1)[0]
    try:
        raw_list = _try_pymupdf(pdf_bytes, dpi, pages)
    except (ImportError, ModuleNotFoundError):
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
    pages = pdf_to_images(pdf_bytes, original_filename, dpi=dpi, pages="first")
    return pages[0]

def pdf_page_count(pdf_bytes: bytes) -> int:
    try:
        import fitz
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        n = len(doc)
        doc.close()
        return n
    except Exception:
        return 1

def is_pdf(filename: str) -> bool:
    return filename.lower().endswith(".pdf")
