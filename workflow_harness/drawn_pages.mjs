// Draws every page of the wiki as our own windows show it, and tells what a reader would stumble over: marks that nobody turned into a look, links that lead nowhere, pictures that aren't there. See test_docs.py
import { drive } from '../aurora_mcp/phone_browser.mjs';

drive(async ({ run, go }) => {
  await go(process.argv[5]);
  return run(`return (async () => {
    const { drawn } = await import(new URL('page/wikipage.js', location));
    const pages = await (await fetch('find/pages.json')).json(), wiki = '${process.argv[6]}';
    const marks = [], nowhere = [], pictures = new Set(), made = {};
    for (const [name, { text }] of Object.entries(pages)) made[name] = drawn(text, { wiki, has: (one) => Object.hasOwn(pages, one), go: () => {} });
    const parts = Object.fromEntries(Object.entries(made).map(([name, page]) => [name, new Set([...page.querySelectorAll('[data-part]')].map((one) => one.dataset.part))]));
    for (const [name, page] of Object.entries(made)) {
      for (const link of page.querySelectorAll('a[href^="#"]')) {
        const [to, part] = link.getAttribute('href').slice(1).split('#');
        if (part === undefined ? to && !pages[to] : !parts[to || name]?.has(decodeURIComponent(part))) nowhere.push([name, link.getAttribute('href')]);
      }
      for (const one of page.querySelectorAll('img')) pictures.add(one.getAttribute('src'));
      page.querySelectorAll('pre, code').forEach((one) => one.remove());
      for (const [hit] of page.textContent.matchAll(/.{0,30}(\\*\\*|\\]\\(|\\|\\s*---|&(?:lt|gt|amp|quot);|<\\/?(?:sub|div|a|img|b|p|br|table|td|tr|details|summary|picture)\\b).{0,30}/g)) marks.push([name, hit]);
    }
    const gone = [], left = [...pictures];
    const some = async () => { for (let one = left.pop(); one; one = left.pop()) if (!(await fetch(one, { method: 'HEAD' })).ok) gone.push(one); };
    await Promise.all([some(), some(), some(), some()]); // all four hundred at once are too many for a small server
    return { pages: Object.keys(pages).length, marks, nowhere, gone, pictures: pictures.size };
  })()`);
});
