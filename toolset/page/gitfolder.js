// The module as a folder of text files, for git: File > A folder for git. What is new on either side stands there before anything is written, and what both have changed is asked, see aurora_mcp/gitfolder.py
import { call, during, element, notice, read } from './small.js';
import { show } from './handover.js';

const FEW = 8;
const KIND = { are: 'the area', git: 'the area', gic: 'the area', dlg: 'the talk', nss: 'the script', utc: 'the creature', uti: 'the item', utp: 'the placeable', utd: 'the door', utm: 'the shop', uts: 'the sound',
  utt: 'the trigger', ute: 'the encounter', utw: 'the waypoint', itp: 'the palette' };
const ALONE = { 'module.ifo': 'the settings of the module', 'module.jrl': 'the journal', 'repute.fac': 'the factions' };
/** hall.are.json: the area hall */
const named = (words) => words.replace(/\b([\w-]+)\.(\w{3})(?:\.json)?\b/g, (all, name, ending) => ALONE[`${name}.${ending}`] ?? (KIND[ending] ? `${KIND[ending]} ${name}` : all));
const some = (names) => names.slice(0, FEW).map(about_).join(', ') + (names.length > FEW ? ` and ${names.length - FEW} more` : '');
const line = (words, className = '') => element('p', words, { className });
/** What the engine says, without what it tells an agent to do next */
const spoken = (said) => said.split('\n').filter((one) => one && !/^(From |OK|COMPILED|\w+: 0 Errors)/.test(one)).map((one) => one.replace(/ Next: .*$/, '').replace(/^Yours stays, theirs is still in the folder/, 'Yours stays').replace('The user makes it one', 'You make it one'))
  .map((one) => (/^(?:New|Changed.*|Gone|Yours stays): \d+ \(/.test(one) ? named(one).replace(/^([^:]+): \d+ \((.+)\)$/, (all, head, names) => `${head}: ${[...new Set(names.split(', '))].join(', ')}`) : one)); // an area is three files, and one thing
/** Bright Hall (hall.are), name: the area Bright Hall, name */
const about_ = (what) => named(what.replace(/^(.+?) \([\w-]+\.(\w{3})\)/, (all, title, ending) => (KIND[ending] ? `${KIND[ending]} ${title}` : all)));
const count = (n) => (n === 1 ? 'one thing' : `${n} things`);

/** on: as in files.js. home: back to the File window */
export async function folder(on, home) {
  const about = await during('Looking what is new', read('choices', 'folder'));
  const wrong = (err) => notice(err.message, { bad: true, long: 12000 });
  const label = element('label', 'The folder. Another one, or one that git has fetched, is typed here', { className: 'named' });
  const where = element('input', undefined, { value: about.folder, maxLength: 300, autocomplete: 'off', spellcheck: false });
  label.append(where);
  const news = element('div', undefined, { className: 'since' });
  if (about.before) {
    news.append(line(about.there.length ? `New in the folder, by somebody else: ${some(about.there)}` : 'Nobody else has changed anything in it.'), line(about.here.length ? `New in your module: ${some(about.here)}` : 'All of your module is in it already.'));
    if (about.both.length) news.append(line(`Changed by both of you, and both changes fit together: ${some(about.both)}`));
    if (about.asks.length) news.append(line(`Changed by both of you, each in another way: ${count(about.asks.length)}. You are asked when you take it in.`, 'word'));
  }
  where.addEventListener('input', () => { news.hidden = where.value.trim() !== about.folder; });
  const place = () => where.value.trim().replace(/"/g, '');
  const share = (what, hand) => call('share_work', { what }, { hand });

  async function take(at) {
    if (at === about.folder && about.asks.length) return decide(at, about.asks);
    try { return await bring(at); } catch (err) { // another folder: only the call itself may ask whether one may look into it
      if (!/Both of you have changed this/.test(err.message)) throw err;
      return decide(at, (await during('Looking what is new', read('choices', `folder ${at}`))).asks);
    }
  }

  /** What both have changed in another way: each with both sides, and yours is chosen */
  function decide(at, asks) {
    const rows = asks.map((one, n) => {
      const row = element('fieldset', undefined, { className: 'sides' });
      row.append(element('legend', about_(one.what)));
      for (const [side, words] of [['mine', 'Yours'], ['theirs', 'Theirs']]) {
        const choice = element('label'), dot = element('input', undefined, { type: 'radio', name: `side_${n}`, value: side, checked: side === 'mine' });
        choice.append(dot, element('b', words), ` ${one[side].replace(/^'(.*)'$/s, '$1')}`);
        row.append(choice);
      }
      return row;
    });
    const list = element('div', undefined, { className: 'decide' });
    list.append(...rows);
    const parts = [line('All else that either of you has changed comes together by itself. Here only one can stay.'), list];
    if (rows.length > 2) {
      const all = element('div', undefined, { className: 'takes' });
      for (const [side, words] of [['mine', 'Yours everywhere'], ['theirs', 'Theirs everywhere']]) {
        const button = element('button', words, { type: 'button' });
        button.addEventListener('click', () => { for (const dot of list.querySelectorAll(`[value=${side}]`)) dot.checked = true; });
        all.append(button);
      }
      parts.splice(1, 0, all);
    }
    show('Both of you have changed the same', parts, [['Not now', home], ['Take it in like that', () => {
      const theirs = rows.flatMap((row, n) => (row.querySelector(':checked').value === 'theirs' ? [n + 1] : []));
      bring(at, !theirs.length ? 'mine' : theirs.length === rows.length ? 'theirs' : `theirs for ${theirs.join(', ')}, mine for the rest`).catch(wrong);
    }, true]]);
  }

  async function bring(at, whose = '') {
    const said = await during('Taking it in', share(`take in the folder "${at}"${whose && `: ${whose}`}`, 'The folder for git taken in'));
    await on.renew();
    const more = /^(?:Changed by both|Yours stays)/m.test(said); // the others don't have that yet
    show('It is taken in', [...spoken(said).map((one) => line(one)), more && line('Save it there now, so that the others get it, too.', 'note')], [['Back', home], ['Good', null, !more], ...(more ? [['Save it there', () => save(at).catch(wrong), true]] : [])]);
  }

  async function save(at, over = '') {
    try {
      const said = await during('Writing the folder', share(`save ${over}as a folder for git into "${at}"`, 'Saved as a folder for git'));
      const [first, ...rest] = spoken(said);
      show('It is written', [line(first, 'word'), ...rest.map((one) => line(one)), line('Now commit it with git, such as in GitHub Desktop. After the others have sent theirs and you have fetched it, take it in here.', 'note')], [['Back', home], ['Good', null, true]]);
    } catch (err) {
      const theirs = /has changed these in .+? since: (.+?)\. Nothing was written/s.exec(err.message);
      if (!theirs) throw err;
      show('Somebody else was there', [line(`These in the folder are new, and your module doesn't have them yet: ${named(theirs[1])}`), line('Nothing was written.')],
        [['Back', home], ['Give theirs up', () => save(at, 'over ').catch(wrong)], ['Take theirs in first', () => take(at).catch(wrong), true]]);
    }
  }

  /** Somebody else's module that git has fetched */
  function another(at) {
    const name = element('input', undefined, { value: at.split(/[\\/]/).filter(Boolean).at(-1).replace(/\W+/g, '_').slice(0, 32), maxLength: 32, pattern: '\\w+', autocomplete: 'off', spellcheck: false });
    const called = element('label', 'Its name', { className: 'named' });
    called.append(name);
    show('A new module out of the folder', [line(`${on.name} stays as it is. You go on in the new one.`), called], [['Back', home], ['Make it', async () => {
      const its = name.value.trim().toLowerCase();
      try {
        await during('Making the module', share(`make a module ${its} from the folder "${at}"`, `Module ${its} made out of a folder`));
        await on.open(its);
        await during('Compiling', call('compile_script', { name: '*' }, { hand: 'All scripts compiled' }));
        await on.renew();
      } catch (err) { wrong(err); }
    }, true]]);
  }

  const first = about.there.length + about.both.length + about.asks.length > 0; // what is new there comes in before one's own goes out
  show('A folder for git', [line('Each area, person, talk and script becomes a text file of its own. Then git shows who has changed what, and what two of you did at the same time comes together here.'), label, news],
    [['Back', home], ['A new module out of it', () => another(place())], ['Take in what is new there', () => take(place()).catch(wrong), first], ['Save it there', () => save(place()).catch(wrong), !first]]);
}
