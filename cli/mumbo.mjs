#!/usr/bin/env node
import { readFileSync } from 'node:fs'
import * as hb from 'harfbuzzjs'
import { reader } from './read.mjs'
const args = process.argv.slice(2), hook = args[0] === '--hook'
const input = hook || !args.length ? readFileSync(0, 'utf8') : args.join(' ')
const say = reader(hb, new Uint8Array(readFileSync(new URL('../dist/MumboSans-Regular.ttf', import.meta.url))).buffer)
if (!hook) console.log(say(input.replace(/\n$/, '')).text)
else {
  // Claude Code UserPromptSubmit hook: the prompt goes through untouched, the font's reading rides along
  const { prompt = '' } = JSON.parse(input), r = say(prompt)
  if (r.changed) console.log(JSON.stringify({ hookSpecificOutput: { hookEventName: 'UserPromptSubmit', additionalContext: `The user's prompt in precise terms, as a likely reading (their own words win where they differ):\n${r.text}` } }))
}
