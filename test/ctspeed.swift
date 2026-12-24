import CoreText; import Foundation
let d = CTFontManagerCreateFontDescriptorsFromURL(URL(fileURLWithPath:CommandLine.arguments[1]) as CFURL) as! [CTFontDescriptor]
let f = CTFontCreateWithFontDescriptor(d[0], 20, nil)
for t in ["it", "it charged me twice", "it charged me twice when i clicked pay twice.", String(repeating:"it charged me twice when i clicked pay twice. fix the login page. ", count:6)] {
  let s = NSAttributedString(string:t, attributes:[NSAttributedString.Key(kCTFontAttributeName as String):f]); var ms:[Double]=[]
  for _ in 0..<4 { let a=DispatchTime.now(); let l=CTLineCreateWithAttributedString(s); _=CTLineGetGlyphCount(l); ms.append(Double(DispatchTime.now().uptimeNanoseconds-a.uptimeNanoseconds)/1e6) }
  print(t.count,"chars", ms.map{String(format:"%.1f",$0)}.joined(separator:" "),"ms") }
