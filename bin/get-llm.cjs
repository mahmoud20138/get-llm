#!/usr/bin/env node
const {spawnSync} = require("node:child_process");
const path = require("node:path");
const os = require("node:os");

function python(args) {
  const candidates = process.env.GET_LLM_PYTHON ? [[process.env.GET_LLM_PYTHON]] :
    process.platform === "win32" ? [["python"], ["py", "-3"], ["python3"]] : [["python3"], ["python"]];
  for (const [exe,...prefix] of candidates) {
    const check = spawnSync(exe, [...prefix, "-I", "-c",
      "import sys;sys.exit(sys.version_info < (3,12))"], {stdio:"ignore", windowsHide:true});
    if (check.status !== 0) continue;
    const run = spawnSync(exe, [...prefix, "-I", "-B", ...args], {stdio:"inherit"});
    if (run.error) console.error(run.error.message);
    return run.status ?? (run.signal ? 128 + os.constants.signals[run.signal] : 1);
  }
  console.error("Get LLM requires Python 3.12+. Set GET_LLM_PYTHON to the interpreter path.");
  return 1;
}

module.exports = python;
if (require.main === module)
  process.exitCode = python([path.join(__dirname, "entry.py"), ...process.argv.slice(2)]);
