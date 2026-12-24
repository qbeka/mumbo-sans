import CoreText; import Foundation
let a = CommandLine.arguments
let d = CTFontManagerCreateFontDescriptorsFromURL(URL(fileURLWithPath:a[1]) as CFURL) as! [CTFontDescriptor]
let f = CTFontCreateWithFontDescriptor(d[0], 20, nil); let cg = CTFontCopyGraphicsFont(f, nil)
while let t = readLine() {
  let s = NSAttributedString(string:t, attributes:[NSAttributedString.Key(kCTFontAttributeName as String):f])
  var out:[String]=[]
  for r in CTLineGetGlyphRuns(CTLineCreateWithAttributedString(s)) as! [CTRun] {
    let n=CTRunGetGlyphCount(r); var g=[CGGlyph](repeating:0,count:n); CTRunGetGlyphs(r,CFRangeMake(0,n),&g)
    out += g.map{ $0==0xFFFF ? "DEL" : ((cg.name(for:$0) as String?) ?? "?") } }
  print(out.joined(separator:" ")) }
