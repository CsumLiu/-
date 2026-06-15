"""
剪贴板诊断工具 — 打印当前剪贴板中所有格式和数据
用于排查图片捕获失败的根本原因
"""
import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPixmap, QImage


def main():
    app = QApplication(sys.argv)
    clipboard = app.clipboard()
    mime = clipboard.mimeData()

    print("=" * 60)
    print("剪贴板诊断 — 当前剪贴板内容分析")
    print("=" * 60)

    # 列出所有 MIME 格式
    formats = mime.formats()
    print(f"\n可用的 MIME 格式 ({len(formats)} 个):")
    for fmt in sorted(formats):
        data = mime.data(fmt)
        size = len(data) if data else 0
        preview = ""
        if size > 0 and size < 200:
            try:
                preview = f" -> {bytes(data)[:100]}"
            except:
                pass
        print(f"  {fmt}  (size={size}){preview}")

    # 逐个检测
    print("\n--- 检测结果 ---")

    # 1) hasImage
    print(f"\n[1] mime.hasImage()      = {mime.hasImage()}")
    if mime.hasImage():
        img = mime.imageData()
        print(f"    imageData() isNull   = {img.isNull() if img else 'None'}")
        if img and not img.isNull():
            print(f"    imageData() size     = {img.width()}x{img.height()}")

    # 2) clipboard.pixmap
    pix = clipboard.pixmap()
    print(f"\n[2] clipboard.pixmap()   = {'有效' if pix and not pix.isNull() else '无效/空'}")
    if pix and not pix.isNull():
        print(f"    pixmap size          = {pix.width()}x{pix.height()}")

    # 3) clipboard.image
    img = clipboard.image()
    print(f"\n[3] clipboard.image()   = {'有效' if img and not img.isNull() else '无效/空'}")
    if img and not img.isNull():
        print(f"    image size           = {img.width()}x{img.height()}")

    # 4) hasText
    print(f"\n[4] mime.hasText()       = {mime.hasText()}")
    if mime.hasText():
        text = mime.text()
        print(f"    text length          = {len(text)}")
        print(f"    text preview         = {text[:80]}")

    # 5) HTML
    if mime.hasHtml():
        html = mime.html()
        print(f"\n[5] mime.hasHtml()       = True")
        print(f"    html length          = {len(html)}")
        # 检查 HTML 中是否有图片
        if "<img " in html.lower() or "src=" in html.lower():
            print(f"    [!] HTML 中包含图片引用")

    # 6) URLs
    if mime.hasUrls():
        urls = mime.urls()
        print(f"\n[6] mime.hasUrls()       = True ({len(urls)} 个)")
        for u in urls:
            path = u.toLocalFile()
            print(f"    url                  = {u.toString()}")
            if path:
                print(f"    localFile            = {path}")
                import os
                if os.path.isfile(path):
                    print(f"    [!] 本地图片文件存在")

    print("\n" + "=" * 60)
    print("诊断完成。请将以上输出反馈给开发者。")
    print("=" * 60)


if __name__ == "__main__":
    main()
