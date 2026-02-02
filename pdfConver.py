import os
from tkinter import filedialog, Tk, Label, Button
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from docx import Document
from pypdf import PdfReader, PdfWriter
from reportlab.platypus import Paragraph
from reportlab.lib.styles import getSampleStyleSheet

# Supported file types
SUPPORTED_IMAGE_EXT = ('.png', '.jpg', '.jpeg', '.webp',)
SUPPORTED_TEXT_EXT = ('.txt',)
SUPPORTED_DOCX_EXT = ('.docx',)
SUPPORTED_PDF_EXT = ('.pdf',)

folder_selected = ""
file_path = []

def is_supported(file):
    return file.lower().endswith(
        SUPPORTED_IMAGE_EXT +
        SUPPORTED_TEXT_EXT +
        SUPPORTED_DOCX_EXT +
        SUPPORTED_PDF_EXT
    )


def draw_text_to_canvas(c, file_path, page_width, page_height):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()

        styles = getSampleStyleSheet()
        style = styles["Normal"]

        margin = 50
        available_width = page_width - 2 * margin
        y = page_height - margin

        for block in text.split("\n\n"):
            p = Paragraph(block.replace("\n", "<br/>"), style)
            w, h = p.wrap(available_width, page_height)

            if y - h < margin:
                c.showPage()
                y = page_height - margin

            p.drawOn(c, margin, y - h)
            y -= h + 10

    except Exception as e:
        print(f"Error reading text file: {file_path}\n{e}")



def draw_docx_to_canvas(c, file_path, page_width, page_height):
    try:
        doc = Document(file_path)
        styles = getSampleStyleSheet()
        style = styles['Normal']
        margin = 50
        y = page_height - margin
        line_spacing = 5

        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                y -= 18
                if y < margin:
                    c.showPage()
                    y = page_height - margin
                continue

            # Create a Paragraph object
            p = Paragraph(text, style)
            available_width = page_width - 2 * margin
            height = 0  # Initialize height before wrapping

            try:
                width, height = p.wrap(available_width, page_height - 2 * margin)
            except Exception as e:
                print(f"Error wrapping paragraph: {text}\n{e}")
                continue

            # Check if the paragraph fits on current page
            if y - height < margin:
                c.showPage()
                y = page_height - margin

            p.drawOn(c, margin, y - height)
            y -= height + line_spacing

    except Exception as e:
        print(f"Error reading DOCX file: {file_path}\n{e}")
def convert_to_pdf():
    global folder_selected

    if not folder_selected:
        status_label.config(text="Please select a folder first.")
        return

    save_path = filedialog.asksaveasfilename(
        defaultextension=".pdf",
        filetypes=[("PDF files", "*.pdf")]
    )
    if not save_path:
        return

    temp_pdfs = []
    final_writer = PdfWriter()
    width, height = A4

    for path in file_path:
        path = os.path.join(folder_selected, path)
        temp_path = None

        try:
            if path.lower().endswith(
                    SUPPORTED_IMAGE_EXT
                    + SUPPORTED_TEXT_EXT
                    + SUPPORTED_DOCX_EXT):
                temp_path = path + ".temp.pdf"
                c = canvas.Canvas(temp_path, pagesize=A4)

                                if path.lower().endswith(SUPPORTED_IMAGE_EXT):
                    try:
                        img = Image.open(path)

                        # Handle transparency: flatten onto white background if needed
                        if img.mode in ("RGBA", "LA"):
                            background = Image.new("RGB", img.size, (255, 255, 255))
                            alpha = img.split()[-1]  # get alpha channel
                            background.paste(img, mask=alpha)
                            img = background
                        else:
                            img = img.convert("RGB")  # ensure RGB for ReportLab

                        # Scale image to fit page
                        img_width, img_height = img.size
                        scale = min(width / img_width, height / img_height)
                        new_width = img_width * scale
                        new_height = img_height * scale

                        # Use ImageReader instead of saving temp file
                        img_reader = ImageReader(img)
                        c.drawImage(
                            img_reader,
                            (width - new_width) / 2,
                            (height - new_height) / 2,
                            new_width,
                            new_height
                        )
                        c.showPage()

                    except Exception as e:
                        print(f"Error processing image {path}:\n{e}")


                elif path.lower().endswith(SUPPORTED_TEXT_EXT):

                    draw_text_to_canvas(c, path, width, height)


                elif path.lower().endswith(SUPPORTED_DOCX_EXT):
                    draw_docx_to_canvas(c, path, width, height)

                c.save()
                temp_pdfs.append(temp_path)

            elif path.lower().endswith(SUPPORTED_PDF_EXT):
                temp_pdfs.append(path)

        except Exception as e:
            print(f"Error processing {path}:\n{e}")

    for temp in temp_pdfs:
        try:
            reader = PdfReader(temp)
            for page in reader.pages:
                final_writer.add_page(page)
        except Exception as e:
            print(f"Error reading temp PDF {temp}:\n{e}")

    try:
        with open(save_path, "wb") as f_out:
            final_writer.write(f_out)
    except Exception as e:
        status_label.config(text=f"Failed to write to final PDF:\n{e}")
        return

    for temp in temp_pdfs:
        if temp.endswith(".temp.pdf") and os.path.exists(temp):
            os.remove(temp)

    status_label.config(text=f"PDF saved to: {save_path}")

def select_folder():
    global folder_selected, file_path
    folder_selected = filedialog.askdirectory()
    if folder_selected:
        file_path = sorted(
            f for f in os.listdir(folder_selected)
            if is_supported(f)
        )
        status_label.config(text=f"{len(file_path)} supported files selected")

root = Tk()
root.title("Folder to PDF Converter")

Label(root, text="Convert folder contents to a single PDF").pack(pady=10)
Button(root, text="Select Folder", command=select_folder).pack(pady=5)
Button(root, text="Convert to PDF", command=convert_to_pdf).pack(pady=5)
status_label = Label(root, text="")
status_label.pack(pady=10)

root.mainloop()



