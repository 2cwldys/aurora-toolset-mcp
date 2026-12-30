// Which names a page file uses without importing them, though another page file has them to give. "node --check" doesn't see that, and a browser only once somebody presses that very button.
// node toolset/undeclared.mjs FOLDER ... tells {files, names, wrong: ["file: name"]}. It reads the files as text and knows only what is written in them here. No library
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
const folders = process.argv.slice(2), files = folders.flatMap((folder) => readdirSync(folder).filter((name) => name.endsWith('.js')).map((name) => join(folder, name)));
// What is said is no code: comments, strings and patterns go, and of a template only the words between the ${}
const bare = (text) => {
  let out = '', at = 0; const deep = [];
  const last = () => out.trimEnd().slice(-1);
  while (at < text.length) {
    const two = text.slice(at, at + 2), one = text[at];
    if (two === '//') { at = text.indexOf('\n', at); if (at < 0) break; continue; }
    if (two === '/*') { at = text.indexOf('*/', at) + 2; continue; }
    if (one === "'" || one === '"') { let end = at + 1; while (text[end] !== one) end += text[end] === '\\' ? 2 : 1; at = end + 1; out += '""'; continue; }
    if (one === '`' || (one === '}' && deep.at(-1) === 0)) { if (one === '}') deep.pop(); let end = at + 1; while (text[end] !== '`' && text.slice(end, end + 2) !== '${') end += text[end] === '\\' ? 2 : 1; if (text[end] === '`') { at = end + 1; out += '""'; } else { deep.push(0); at = end + 2; out += '""+'; } continue; }
    if (one === '/' && (/[(,=:[!&|?{};+>]/.test(last()) || /\breturn$/.test(out.trimEnd()) || !last())) { let end = at + 1, inside = false; while (inside || text[end] !== '/') { if (text[end] === '\\') end += 1; else if (text[end] === '[') inside = true; else if (text[end] === ']') inside = false; end += 1; } at = end + 1; out += '""'; continue; }
    if (deep.length) { if (one === '{') deep[deep.length - 1] += 1; if (one === '}') deep[deep.length - 1] -= 1; }
    out += one; at += 1;
  }
  return out;
};
/** The names that stand between two places of a pattern: {a, b: c, d = 1}, [e, ...f], or one alone. What stands behind an = is no name of its own */
const named = (pattern) => [...pattern.replace(/=(?!>)[^,}\])]*/g, '').matchAll(/([\w$]+)\s*(:)?/g)].filter(([, , key]) => !key).map(([, name]) => name);
/** Where the bracket that opens at `at` closes */
const closes = (text, at) => { let deep = 0; for (let n = at; n < text.length; n += 1) { if ('([{'.includes(text[n])) deep += 1; else if (')]}'.includes(text[n]) && !(deep -= 1)) return n; } return text.length; };
/** The names behind a const, let or var that ends before `at`: more than one, with commas between them, and each may be a pattern */
const lets = (text, at) => {
  const names = [];
  while (at < text.length) {
    const end = '{['.includes(text[at]) ? closes(text, at) + 1 : at + /^[\w$]*/.exec(text.slice(at, at + 99))[0].length;
    names.push(...named(text.slice(at, end)));
    at = end;
    while (at < text.length && !',;)'.includes(text[at]) && !/^\s*(?:of|in)\b/.test(text.slice(at, at + 9))) at = '([{'.includes(text[at]) ? closes(text, at) + 1 : text[at] === '\n' && !/^\s*[,?:.&|+*=)]/.test(text.slice(at, at + 99)) && !/[=,(?:&|+]\s*$/.test(text.slice(at - 9, at)) ? text.length : at + 1;
    if (text[at] !== ',') break;
    at += 1 + /^\s*/.exec(text.slice(at + 1, at + 200))[0].length;
  }
  return names;
};
const code = new Map(files.map((file) => [file, bare(readFileSync(file, 'utf8'))]));
const given = new Set();
for (const text of code.values()) {
  for (const [, name] of text.matchAll(/\bexport\s+(?:async\s+)?(?:function\*?|class)\s+([\w$]+)/g)) given.add(name);
  for (const { index, 0: word } of text.matchAll(/\bexport\s+(?:const|let)\s+/g)) for (const name of lets(text, index + word.length)) given.add(name);
  for (const [, names] of text.matchAll(/\bexport\s*\{([^}]*)\}/g)) for (const one of names.split(',')) if (one.trim()) given.add(one.trim().split(/\s+as\s+/).at(-1));
}
const declared = (text) => {
  const names = new Set(), add = (some) => some.forEach((name) => names.add(name));
  for (const [, some] of text.matchAll(/\bimport\s*([^;"]*?)\s*from\b/g)) add([...some.matchAll(/([\w$]+)(?!\s+as\b)(?![\w$])/g)].map(([, name]) => name));
  for (const [, name] of text.matchAll(/\b(?:function\*?|class)\s+([\w$]+)/g)) names.add(name);
  for (const { index, 0: word } of text.matchAll(/\b(?:const|let|var)\s+/g)) add(lets(text, index + word.length));
  for (const { index } of text.matchAll(/\(/g)) { // what a function is given
    const end = closes(text, index);
    if (/^\s*(?:=>|\{)/.test(text.slice(end + 1, end + 20)) && !/\b(?:if|for|while|switch)\s*(?:await\s*)?$/.test(text.slice(Math.max(0, index - 20), index))) add(named(text.slice(index + 1, end)));
  }
  for (const [, name] of text.matchAll(/([\w$]+)\s*=>/g)) names.add(name);
  for (const [, name] of text.matchAll(/^\s+(?:static\s+)?#?([\w$]+)\s*=[^=>]/gm)) names.add(name); // a field of a class
  return names;
};
const wrong = [];
for (const [file, text] of code) {
  const own = declared(text), used = text.replace(/\bimport\s*[^;(]*?\bfrom\b|\bexport\s*\{[^}]*\}/g, '');
  for (const [, name] of used.matchAll(/(?<![\w$.]|\.\s)([\w$]+)(?!\s*:(?!:))(?![\w$])/g)) if (given.has(name) && !own.has(name) && !wrong.includes(`${file}: ${name}`) && !new RegExp(`(?:^|[;{}]|\\b(?:async|static|get|set))\\s*${name.replace(/\$/g, '\\$')}\\s*\\([^;]*?\\)\\s*\\{`, 'm').test(text)) wrong.push(`${file}: ${name}`);
}
console.log(JSON.stringify({ files: files.length, names: given.size, wrong }, null, 1));
