// What only reads is asked again. A browser drops a line now and then: the network of the computer changes, or a busy computer has no room for one more. Nobody shall have to load a page anew for that.
const WAITS = [300, 1000, 3000];

/** What ask() brings. If no answer came at all, it is asked again after a while, three times at most. An answer that came and says no is one: that goes to whoever asked.
    Only for what changes nothing: whoever builds something would build it twice */
export async function oncemore(ask, waits = WAITS) {
  for (const wait of waits) {
    try {
      return await ask();
    } catch (err) {
      if (!(err instanceof TypeError)) throw err; // a line that broke is one in every browser, only its words are others
      console.info(`Asked once more, for ${err}`);
      await new Promise((done) => setTimeout(done, wait));
    }
  }
  return ask();
}
