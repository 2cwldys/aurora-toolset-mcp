// A thing in an area, a line of a talk and an entry of a list are named by their number, and as soon as one is taken away the next one has it. So a second press of Delete, quicker than the first one is
// written, took that one, too

/** The same, but until it is done it does nothing when it is called again -> what the first call comes to */
export function once(run) {
  let now = null;
  return (...given) => {
    now ??= (async () => run(...given))().finally(() => { now = null; });
    return now;
  };
}
