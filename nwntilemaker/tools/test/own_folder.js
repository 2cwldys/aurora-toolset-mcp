// Import this before lib/project.js: designs are then saved in a folder of this test, not among the real tilesets.
// Test files run at the same time, and another one could read a tileset that is just being made or removed.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

process.env.TILEFORGE_TILESETS = fs.mkdtempSync(path.join(os.tmpdir(), "tileforge-sets-"));
