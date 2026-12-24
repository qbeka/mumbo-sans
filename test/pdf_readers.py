"""What do different PDF readers get out of a PDF set in the font? usage: pdf_readers.py file.pdf"""
import sys, logging; logging.disable(50); p = sys.argv[1]
def c(t): return ' '.join(t.replace('\u200b', '').split())
import pypdf, pdfplumber, fitz, pypdfium2, subprocess, shutil
print('pypdf     ', c(pypdf.PdfReader(p).pages[0].extract_text()))
print('pdfplumber', c(pdfplumber.open(p).pages[0].extract_text()))
print('pymupdf   ', c(fitz.open(p)[0].get_text()))
print('pdfium    ', c(pypdfium2.PdfDocument(p)[0].get_textpage().get_text_range()))
js = "import('pdfjs-dist/legacy/build/pdf.mjs').then(async m=>{const d=await m.getDocument({url:process.argv[1],verbosity:0}).promise;const t=await(await d.getPage(1)).getTextContent();console.log(t.items.map(i=>i.str).join(''))})"
print('pdf.js    ', c(subprocess.run(['node', '-e', js, p], capture_output=True, text=True).stdout))
if shutil.which('pdftotext'): print('poppler   ', c(subprocess.run(['pdftotext', p, '-'], capture_output=True, text=True).stdout))
