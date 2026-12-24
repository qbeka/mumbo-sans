#!/bin/zsh
# what text does a PDF made with the font contain?  usage: pdf.sh font.woff2 "text"
D=$(mktemp -d); cp $1 $D/f.woff2; print -r -- "<meta charset=utf-8><style>@font-face{font-family:M;src:url(f.woff2)}p{font:30px M}</style><p>$2" > $D/m.html; cd $D
python3 -m http.server 8933 >/dev/null 2>&1 & SP=$!; sleep 1
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --no-pdf-header-footer --user-data-dir=$D/p --virtual-time-budget=4000 --print-to-pdf=$D/v.pdf http://localhost:8933/m.html >/dev/null 2>&1; kill $SP
[ -n "$KEEP" ] && cp v.pdf $KEEP
print 'import PDFKit\nprint(PDFDocument(url:URL(fileURLWithPath:"v.pdf"))!.string!)' > t.swift; swift t.swift
