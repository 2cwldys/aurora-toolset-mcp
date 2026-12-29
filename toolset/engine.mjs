// The engine as this window's worker. It is the same program that Claude and the local agent talk to (aurora_mcp.py), spoken to in the same way: MCP, a line of JSON each over stdin and stdout.
// So every button here is a tool call that an agent could make, too, with the same checks, copies and backups. Nothing else changes a module.
import { spawn } from 'node:child_process';
import { createInterface } from 'node:readline';

const VERSION = '2025-06-18'; // of MCP: a version that the engine speaks with every client
const LAST = 4000; // characters of what the engine writes beside its answers, for when it ends by itself

export class Engine {
  /** command: [program, ...arguments]; name: what it calls itself; asks(question) answers what the engine wants to know of a person -> {action, content}; far({...}) hears how far a long step is; ended(why) that it is gone */
  constructor(command, { cwd, env = {}, name = 'toolset window', asks = async () => ({ action: 'cancel' }), far = () => {}, ended = () => {} } = {}) {
    Object.assign(this, { command, cwd, env, name, asks, far, ended, waiting: new Map(), number: 0, said: '', worker: null });
  }

  /** Starts it, or gives the start that is on its way */
  start() {
    this.starting ??= this.#begin().catch((err) => {
      this.starting = null;
      throw err;
    });
    return this.starting;
  }

  async #begin() {
    const [program, ...given] = this.command;
    const worker = spawn(program, given, { cwd: this.cwd, env: { ...process.env, ...this.env }, stdio: ['pipe', 'pipe', 'pipe'], windowsHide: true });
    this.worker = worker;
    this.said = '';
    worker.stderr.on('data', (data) => { this.said = (this.said + data).slice(-LAST); });
    worker.stdin.on('error', () => {}); // it ended while something was written to it: its end says so
    createInterface({ input: worker.stdout }).on('line', (line) => this.#hears(line));
    const gone = (why) => {
      if (this.worker !== worker) return;
      this.worker = this.starting = null;
      const err = Object.assign(new Error(why), { gone: true }); // whoever only wanted to know something can ask the next one
      for (const { failed } of this.waiting.values()) failed(err);
      this.waiting.clear();
      this.ended(why);
    };
    worker.on('error', (err) => gone(`The engine couldn't be started: ${err.message}`));
    worker.on('exit', (code) => gone(`The engine has ended (${code}). ${this.said.trim().split('\n').at(-1) ?? ''}`.trim()));
    this.about = await this.#ask('initialize', { protocolVersion: VERSION, capabilities: { elicitation: {} }, clientInfo: { name: this.name, version: '1' } });
    this.#write({ method: 'notifications/initialized' });
  }

  #write(what) {
    this.worker?.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', ...what })}\n`);
  }

  #ask(method, params) {
    if (!this.worker) return Promise.reject(new Error('The engine is not running.'));
    this.number += 1;
    const id = this.number;
    return new Promise((done, failed) => {
      this.waiting.set(id, { done, failed });
      this.#write({ id, method, params });
    });
  }

  async #hears(line) {
    let what;
    try { what = JSON.parse(line); } catch { return; } // something printed what isn't for us
    if (what.method === 'elicitation/create') {
      const result = await this.asks(what.params).catch(() => ({ action: 'cancel' }));
      this.#write({ id: what.id, result });
    } else if (what.method === 'ping') {
      this.#write({ id: what.id, result: {} });
    } else if (what.method === 'notifications/progress') {
      this.far(what.params);
    } else if (what.method && what.id !== undefined) {
      this.#write({ id: what.id, error: { code: -32601, message: 'This window has nothing of that kind' } });
    } else if (this.waiting.has(what.id)) {
      const { done, failed } = this.waiting.get(what.id);
      this.waiting.delete(what.id);
      if (what.error) failed(new Error(what.error.message));
      else done(what.result);
    }
  }

  /** Calls a tool -> {text, pictures, wrong: whether the engine refused or failed}. meta: what no model could say, such as that a person did it with their own hand */
  async call(name, given = {}, meta = {}) {
    await this.start();
    const { content = [], isError = false } = await this.#ask('tools/call', { name, arguments: given, _meta: { progressToken: this.number + 1, ...meta } });
    const those = (kind) => content.filter((one) => one.type === kind);
    return { text: those('text').map((one) => one.text).join('\n'), pictures: those('image').map((one) => `data:${one.mimeType};base64,${one.data}`), wrong: isError };
  }

  /** Reads what the page needs to draw something: a resource in JSON, see aurora_mcp/panels.py */
  async read(uri) {
    await this.start();
    const { contents } = await this.#ask('resources/read', { uri });
    return JSON.parse(contents[0].text);
  }

  /** Without its input it ends by itself, and saves what it holds. It gets a moment for that */
  stop() {
    const { worker } = this;
    this.worker = this.starting = null;
    if (!worker || worker.exitCode !== null) return Promise.resolve();
    return new Promise((done) => {
      const late = setTimeout(() => worker.kill(), 5000);
      worker.on('exit', () => { clearTimeout(late); done(); });
      worker.stdin.end();
    });
  }
}
