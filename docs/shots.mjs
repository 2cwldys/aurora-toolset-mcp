// What docs/make_shots.py does in the window of our own toolset: it builds a small harbor and a tavern, and takes the pictures of the wiki. A browser without a window, the engine on the files alone.
import { drive, sleep } from '../aurora_mcp/phone_browser.mjs';
import { atHand } from '../toolset/at_hand.mjs';

const url = process.argv[5];

const SCRIPTS = {
  has_five_gold: ['int StartingConditional()', '{', '    object oPC = GetPCSpeaker();', '    return GetGold(oPC) >= 5;', '}'],
  pay_bed: ['void main()', '{', '    object oPC = GetPCSpeaker();', '    TakeGoldFromCreature(5, oPC, TRUE);', '    SetLocalInt(OBJECT_SELF, "BEDS", GetLocalInt(OBJECT_SELF, "BEDS") + 1);',
    '    DelayCommand(2.0, SpeakString("Fresh sheets for the guest!"));', '}'],
  buy_a_drink: ['// Marta sells a drink for five gold', 'void main()', '{', '    object oPC = GetPCSpeaker();', '    if (GetGold(oPC) < 5)', '    {', '        SpeakString("Come back when you have five gold.");',
    '        return;', '    }', '    TakeGoldFromCreature(5, oPC, TRUE);', '    SpeakString("One ale, there you go!");', '    SetLocalInt(OBJECT_SELF, "SOLD", GetLocalInt(OBJECT_SELF, "SOLD") + 1);',
    '    DelayCommand(3.0, SpeakString("Another one?"));', '}'],
};
const TALK = [{ text: 'Welcome to the Drowned Bell! What shall it be?', replies: [
  { text: 'A bed for the night.', if: 'has_five_gold', do: 'pay_bed', replies: [{ text: 'Five gold, and the sheets are clean. Up the stairs, second door.', replies: [{ text: 'Good night.' }] }] },
  { text: 'Why does nobody go down to the cellar?', replies: [{ text: 'There is nothing down there. <red>Nothing.</red> Shall I bring you some soup?', replies: [{ text: 'Soup sounds good.' }] }] },
  { text: 'Nothing, thank you.' }] }];
const BUILD = [ // [tool, what it is given], one after the other
  ['open_module', { module: 'the_drowned_bell', create: true }],
  ['new_area', { name: 'Gull Harbor', tileset: 'Rural', width: 8, height: 8, rooms: 'a fishing village by a lake with a well and three houses', mood: 'bright day' }],
  ['new_area', { name: 'The Drowned Bell', tileset: 'City Interior', rooms: 'a tavern with a large taproom with a bar and long tables, a kitchen, a storeroom and two guest rooms' }],
  ['make_person', { who: 'a stout innkeeper woman in a green dress', name: 'Marta Reed', area: 'The Drowned Bell' }],
  ['make_person', { who: 'a bearded dwarven smith in a brown leather apron', name: 'Borin', area: 'The Drowned Bell', next_to: 'Marta Reed' }],
  ['make_person', { who: 'an elven woman in a green dress with red hair, a bard', name: 'Lia', area: 'The Drowned Bell', next_to: 'Borin' }],
  ['make_person', { who: 'a town guard, a human fighter in chainmail with a red cloak and a halberd', name: 'Bran', area: 'Gull Harbor', x: 38, y: 46 }],
  ['make_person', { who: 'an old fisherman in a simple brown shirt', name: 'Old Tom', area: 'Gull Harbor', next_to: 'Bran' }],
  ...Object.entries(SCRIPTS).map(([name, lines]) => ['make_script', { name, code: `${lines.join('\n')}\n` }]),
  ['place', { area: 'The Drowned Bell', things: [{ kind: 'placeable', what: 'x3_plc_jars001', next_to: 'Marta Reed' }] }], // empty jars, so that the check has a line
  ['write_conversation', { name: 'marta', speaker: 'Marta Reed', lines: TALK }],
];

drive(async ({ call, run, shot }) => {
  const { until, calm } = atHand({ call, run, shot }, 'shots');
  const failed = {}, asks = {};
  const size = async (width, height) => { await call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false }); await sleep(900); };
  const asked = async (name) => { asks[name] = await run("const { left, top, right, bottom } = $('ask').getBoundingClientRect(); return [left, top, right, bottom].map(Math.round)"); await shot(name); }; // what stands in the box is cut out with a narrow edge
  const menu = async (name, words) => { await button('#menus button', name); await sleep(300); if (words) { await button('#drop button', words); await until("$('ask').open"); await sleep(900); } };
  const click = (selector) => run(`document.querySelector(${JSON.stringify(selector)}).click()`);
  const button = (where, words) => run(`[...document.querySelectorAll(${JSON.stringify(where)})].find((one) => one.innerText.trim().startsWith(${JSON.stringify(words)})).click()`);
  const key = async (name, code, modifiers = 0) => { for (const type of ['keyDown', 'keyUp']) await call('Input.dispatchKeyEvent', { type, key: name, windowsVirtualKeyCode: code, modifiers }); };
  const mouse = (type, x, y, more = {}) => call('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' && !more.buttons ? 'none' : 'left', clickCount: 1, ...more });
  const done = async (ms) => { await sleep(ms); await calm(); };
  const fresh = async () => { // the page anew, so that no picture depends on the one before
    await size(1280, 800);
    await call('Page.navigate', { url });
    await until('document.documentElement?.dataset.ready', 90);
    await run("document.querySelector('#first .rows button')?.click()");
    await until("document.documentElement?.dataset.shown?.startsWith('area:')", 90);
    await calm();
  };
  const last = () => run("return $('undo').title"); // what Undo would take back
  /** Takes back what was changed for a picture, and nothing else: a change that didn't come about would take a thing of the module with it. was: last() before it */
  const back = async (was) => { if (await last() !== was) { await click('#undo'); await done(2000); } };
  /** Opens a row of the tree until one stands below it whose key begins so. A row that is open already is closed by a click */
  const unfold = async (key, below) => {
    for (let n = 0; n < 4; n++) {
      if (await run(`return Boolean(document.querySelector('#tree [data-key^="${below}"]'))`)) return;
      await click(`#tree [data-key="${key}"]`);
      await sleep(900);
    }
    throw new Error(`${key} stays closed. The tree has: ${await run("return document.querySelector('#tree').innerText.replace(/\\s+/g, ' ').slice(0, 300)")}`);
  };
  const area = async (code) => {
    await click(`#tree [data-key="area:${code}"]`);
    await until(`document.documentElement.dataset.shown === 'area:${code}'`, 90);
    await done(800);
    await unfold(`area:${code}`, `in:${code}/`);
    await unfold(`in:${code}/creature`, `thing:${code}/creature/`);
  };
  const near = async (which) => { await click(`#tree [data-key="${which}"]`); await done(1500); await click('#near'); await done(2500); };
  const layer = async (act) => { await click('#layered'); await sleep(400); await act(); await sleep(900); await run("if (!$('layers').hidden) $('layered').click()"); await sleep(600); };
  const cut = () => layer(() => button('#layers button', '2 m'));
  const MARTA = 'thing:thedrownedbell/creature/0';
  /** The tavern with its walls cut off, the innkeeper chosen */
  const tavern = async () => { await area('thedrownedbell'); await cut(); await near(MARTA); };
  const let_go = async () => { await run("$('view').focus()"); await key('Escape', 27); await sleep(700); };
  const pick = async (kind, words, many) => { // that many things of the tavern whose names begin so, all chosen
    await run(`if (!document.querySelector('#tree [data-key="thing:thedrownedbell/${kind}/0"]')) document.querySelector('#tree [data-key="in:thedrownedbell/${kind}"]').click()`);
    await sleep(500);
    const keys = await run(`return [...document.querySelectorAll('#tree [data-key^="thing:thedrownedbell/${kind}/"]')].filter((one) => one.innerText.trim().startsWith('${words}')).slice(0, ${many}).map((one) => one.dataset.key)`);
    for (const [n, one] of keys.entries()) { await run(`document.querySelector('#tree [data-key="${one}"]').dispatchEvent(new MouseEvent('click', { bubbles: true, ctrlKey: ${n > 0} }))`); await done(1200); }
  };
  const own = async (kind, given) => {
    await click(`#kit [data-kit=${kind}]`);
    await until(`!$('own').hidden && document.querySelector('#kit [data-kit=${kind}][aria-pressed=true]')`);
    await done(900);
    await click('#own');
    await until("$('ask').open && document.querySelector('#ask form')");
    for (const [name, value] of given) { // one after the other: a choice shows other questions
      await run(`const one = document.querySelector('#ask form').elements[${JSON.stringify(name)}]; if (${typeof value === 'number'}) one.selectedIndex = ${Number(value)}; else one.value = ${JSON.stringify(value)}; for (const type of ['input', 'change']) one.dispatchEvent(new Event(type, { bubbles: true }))`);
      await sleep(300);
    }
    await sleep(500);
  };
  const script = async (name) => {
    await unfold('scripts', 'script:');
    await run(`[...document.querySelectorAll('#tree [data-key]')].find((one) => one.innerText.trim() === '${name}').click()`);
    await done(2500);
    for (const line of ['7', '12']) { await run(`[...document.querySelectorAll('#read span')].find((one) => one.textContent.trim() === '${line}')?.click()`); await sleep(300); }
  };

  const PICTURES = {
    tavern: async () => { // also the bar, and the room seen into
      await tavern(); await shot('tavern');
      await click('#layered'); await sleep(900); await shot('show');
    },
    menus: async () => { // the window as it is on a wide screen
      await size(1600, 900); await tavern(); await shot('bar');
      await menu('Tools'); await shot('menus'); await run("document.body.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true }))");
      await menu('Tools', 'Scripts'); await asked('scripts'); await run("$('ask').close()");
      await menu('Help', 'Where everything is'); await run('document.activeElement.blur()'); await asked('everything'); await run("$('ask').close()");
      await key('k', 75, 2); await until("$('ask').open && document.querySelector('#ask .pick')"); await sleep(800); await shot('list');
    },
    walk: async () => {
      await tavern(); await click('#home'); await done(2500); await shot('cut_all');
      await layer(() => click('#layers [data-kind=walk]')); await done(1500); await shot('walk');
    },
    turned: async () => {
      await area('thedrownedbell'); await cut();
      const was = await last();
      await run("const one = [...document.querySelectorAll('#right select')].find((s) => [...s.options].some((o) => /right/i.test(o.text))); one.value = [...one.options].find((o) => /right/i.test(o.text)).value; one.dispatchEvent(new Event('change', { bubbles: true }))");
      await done(3000); await click('#home'); await done(2500); await shot('turned'); await back(was);
    },
    ruler: async () => {
      await tavern(); await let_go();
      await click('#layered'); await sleep(400); await button('#layers button', 'Measure a way'); await sleep(800);
      for (const [x, y] of [[345, 620], [520, 640], [780, 560]]) { await mouse('mouseMoved', x, y); await sleep(300); await mouse('mousePressed', x, y, { buttons: 1 }); await mouse('mouseReleased', x, y); await sleep(600); }
      await mouse('mouseMoved', 800, 450); await sleep(1500); await shot('ruler');
    },
    cast: async () => {
      await tavern();
      await button('#right .tabs button', 'Try'); await until("document.querySelector('#right .tries input')");
      await run("document.querySelector('#right .tries input').focus()"); await call('Input.insertText', { text: 'magic missile' });
      await until("document.querySelector('#right .spells button')");
      await click('#right .spells button'); await until("document.querySelector('#right .trial li')"); await sleep(1200);
      await run("document.querySelector('#right .trial').scrollIntoView({ block: 'end' })"); await sleep(1200); await shot('cast');
    },
    many: async () => {
      await tavern(); await let_go();
      await mouse('mousePressed', 310, 380, { buttons: 1, modifiers: 8 });
      for (let i = 1; i <= 8; i += 1) await mouse('mouseMoved', 310 + 61 * i, 380 + 35 * i, { buttons: 1, modifiers: 8 });
      await mouse('mouseReleased', 798, 660, { modifiers: 8 }); await done(2000); await shot('many');
    },
    kegs: async () => { // locked at once, in a row, and kept as a set
      await tavern(); await let_go(); await pick('placeable', 'Keg', 2);
      await button('#right .tabs button', 'Lock'); await sleep(1500);
      const was = await last();
      await click('#right .fields input[type=checkbox]'); await done(3000); await shot('shared'); await back(was);
      await pick('placeable', 'Keg', 3);
      await button('.arrange button', 'In one row'); await done(3000); await shot('rows'); await back(was);
      await button('#right button', 'Keep as a set'); await until("$('ask').open && document.querySelector('#ask [name=name]')");
      await run("document.querySelector('#ask [name=name]').value = 'By the kegs'"); await click('#ask .first'); await done(2000);
      await button('#sides button', 'Palette'); await until("document.querySelector('#palette [data-key=\"put:set\"]')"); await click('#palette [data-key="put:set"]');
      await until("[...document.querySelectorAll('#palette .row[data-key]')].some((one) => one.innerText.includes('By the kegs'))");
      await button('#palette .row[data-key]', 'By the kegs'); await sleep(2000); await mouse('mouseMoved', 640, 620); await sleep(2500); await shot('sets');
      await key('Escape', 27); await sleep(600);
      await run("[...document.querySelectorAll('#palette .row[data-key]')].find((one) => one.innerText.includes('By the kegs')).querySelector('button, .away')?.click()"); // nothing of this stays in the palette
      await sleep(800); await run("if ($('ask').open) document.querySelector('#ask .first').click()"); await sleep(800);
    },
    door: async () => { await tavern(); await own('door', [['name', 'The iron door'], ['lock', 1], ['hard', '25'], ['key', 'IRON_KEY']]); await shot('own'); },
    encounter: async () => {
      await tavern(); await own('encounter', [['how', 'say'], ['name', 'Smugglers by the road'], ['who', 'three bandits'], ['where', 'at the bar']]); await shot('encounter');
    },
    lists: async () => {
      await tavern();
      await click('#check'); await until('document.documentElement.dataset.checked'); await sleep(2500);
      await run("$('only').value = 'empty'; $('only').dispatchEvent(new Event('input'))"); await sleep(1500); await shot('check_search');
      await click('#shut'); await sleep(600);
      await run("$('search').value = 'gold'; $('search').dispatchEvent(new Event('input'))"); await until("document.querySelector('#tree [data-key=\"found:0\"]')"); await sleep(1500);
      await click('#tree [data-key=texts] .add'); await until("$('ask').open");
      await run("$('ask').querySelector('[name=old]').value = 'gold'; $('ask').querySelector('[name=now]').value = 'silver'"); await sleep(800); await shot('search');
    },
    script: async () => {
      await script('buy_a_drink'); await shot('marks');
      await button('#read button', 'Try it'); await done(4000); await shot('try');
    },
    talk: async () => {
      await unfold('talks', 'talk:'); await click('#tree [data-key^="talk:"]'); await done(3000);
      await button('#read button', 'Play'); await done(2500); await button('#read button', 'A bed for the night'); await done(2500); await shot('talk_played');
    },
    writs: async () => { // last, for it gives Marta more to say
      await run(`const { call } = await import('./page/small.js'); await call('make_writs', { what: 'Marta Reed hands out writs: 3 goblins in Gull Harbor for 100 gold and 40 xp, see Gull Harbor for 30 gold, 4 wolf pelts for 80 gold, for levels 1 to 5' }, { hand: 'pictures' })`);
      await tavern();
      await click('#plays'); await until("document.querySelector('#game header .gold')"); await done(1500);
      const game = async (words) => { await button('#game button', words); await done(1200); };
      for (const its of ['Goblins', 'Wolf Pelts']) {
        await game('Around');
        await run("[...document.querySelectorAll('#game .opened button')].find((one) => one.innerText.includes('Marta')).click()"); await until("document.querySelector('#game .speaks')"); await done(800);
        await game('Do you have any writs'); await game(`What is the writ "${its}`); await game('I will do it'); await run("document.querySelector('#game .speaks button').click()"); await done(800);
      }
      await game('Bag');
      await run("[...document.querySelectorAll('#game .opened p')].find((one) => one.innerText.startsWith('Writ: Goblins')).querySelector('button').click()"); await done(800); await shot('writ_paper');
      await run("[...document.querySelectorAll('#game .opened p')].find((one) => one.innerText.startsWith('Book of Writs')).querySelector('button').click()"); await until("document.querySelector('#game .speaks')"); await done(800);
      await game('Goblins'); await shot('writ_book');
    },
  };

  await call('Emulation.setTouchEmulationEnabled', { enabled: false });
  await size(1280, 800);
  await call('Page.navigate', { url });
  await until('document.documentElement?.dataset.ready', 90);
  if (process.argv[6] === 'build') {
    for (const [tool, given] of BUILD) await run(`const { call } = await import('./page/small.js'); await call(${JSON.stringify(tool)}, ${JSON.stringify(given)}, { hand: 'pictures' })`);
  }
  const wanted = process.argv[7] ? process.argv[7].split(',') : Object.keys(PICTURES);
  for (const name of wanted) {
    for (let turn = 1; turn <= 2; turn += 1) { // a busy computer can be too slow for one picture
      try {
        await fresh();
        await PICTURES[name]();
        delete failed[name];
        break;
      } catch (err) {
        failed[name] = String(err?.message ?? err).slice(0, 600);
      }
    }
  }
  return { failed, asks };
}, 600);
