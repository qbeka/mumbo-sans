// Runs HarfBuzz inside the extension, so page security rules and page scripts stay out of it.
import * as hb from './hb/index.mjs'
import { reader, rewrite } from './read.mjs'
const say = reader(hb, await (await fetch('MumboSans-Regular.ttf')).arrayBuffer())
addEventListener('message', (e) => { if (e.source === parent && e.ports[0]) e.ports[0].onmessage = (m) => e.ports[0].postMessage({ id: m.data.id, ...rewrite(say, m.data.text, new Set(m.data.kept)) }) })
parent.postMessage('mumbo-ready', '*')
