// Use the site in Safari's engine: type, finish a sentence, print what the box holds, take a picture.  usage: webkit_site url out.png
import WebKit
let a = CommandLine.arguments, app = NSApplication.shared; app.setActivationPolicy(.prohibited)
let w = WKWebView(frame: NSRect(x: 0, y: 0, width: 1200, height: 620)), win = NSWindow(contentRect: w.frame, styleMask: .borderless, backing: .buffered, defer: false)
win.contentView = w; w.load(URLRequest(url: URL(string: a[1])!))
// real key presses, because a script may not nest one edit inside another
func press(_ c: String, _ code: UInt16 = 0) {
  for t in [NSEvent.EventType.keyDown, .keyUp] { let e = NSEvent.keyEvent(with: t, location: .zero, modifierFlags: [], timestamp: ProcessInfo.processInfo.systemUptime, windowNumber: win.windowNumber, context: nil, characters: c, charactersIgnoringModifiers: c, isARepeat: false, keyCode: code)!
    if t == .keyDown { w.keyDown(with: e) } else { w.keyUp(with: e) } } }
func pause(_ s: Double) async { try? await Task.sleep(nanoseconds: UInt64(s * 1e9)) }
func type(_ t: String) async { for c in t { press(String(c)); await pause(0.05) }; await pause(1.5) }
@MainActor func held(_ n: String) async { print(n, (try? await w.evaluateJavaScript("JSON.stringify(document.getElementById('say').value)")) ?? "?") }
Task { @MainActor in
  await pause(5); win.makeFirstResponder(w)
  _ = try? await w.evaluateJavaScript("{const b=document.getElementById('say');b.dispatchEvent(new Event('pointerdown'));b.focus();b.select();window.ms=[];let t=0;b.addEventListener('keydown',()=>{t=performance.now()},true);b.addEventListener('input',()=>{requestAnimationFrame(()=>ms.push(performance.now()-t))},true)};1")
  await type("it charged me twice when i clicked pay twice"); await held("typed    ")
  await type(". "); await held("finished ")
  press("\u{7f}", 51); await pause(1); await held("backspace")
  await type(". "); await type("let me drag the cards around. fix the login page. "); await held("more     ")
  print("ms per key, middle and worst:", (try? await w.evaluateJavaScript("ms.sort((a,b)=>a-b);[ms[ms.length>>1],ms.at(-1)].map(x=>x.toFixed(0)).join(' ')")) ?? "?")
  await pause(1)
  if let i = try? await w.takeSnapshot(configuration: nil), let t = i.tiffRepresentation, let p = NSBitmapImageRep(data: t) { try? p.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[2])) }
  exit(0)
}
app.run()
