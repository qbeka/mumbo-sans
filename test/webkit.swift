// Render the font in Safari's engine, typing one letter at a time.  usage: webkit url out.png
import WebKit
let a = CommandLine.arguments, app = NSApplication.shared; app.setActivationPolicy(.prohibited)
let w = WKWebView(frame: NSRect(x: 0, y: 0, width: 1200, height: 420))
let win = NSWindow(contentRect: w.frame, styleMask: .borderless, backing: .buffered, defer: false); win.contentView = w
w.load(URLRequest(url: URL(string: a[1])!))
DispatchQueue.main.asyncAfter(deadline: .now() + 9) { w.takeSnapshot(with: nil) { i, _ in
  if let t = i?.tiffRepresentation, let b = NSBitmapImageRep(data: t) { try? b.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[2])) }; exit(0) } }
app.run()
