const fs = require("node:fs");
const path = require("node:path");
const validator = require("gltf-validator");
const root = path.join(__dirname, "..");

async function check() {
  for (const n of ["Kael_Guild15", "Kael_Guild15_Fit"]) {
    const bytes = fs.readFileSync(path.join(root, "export", n + ".glb"));
    const report = await validator.validateBytes(new Uint8Array(bytes), {
      uri: n + ".glb", maxIssues: 20000,
    });
    fs.writeFileSync(path.join(root, "proof", n + "-khronos.json"), JSON.stringify(report, null, 2));
    const {numErrors, numWarnings, messages} = report.issues;
    console.log(n, numErrors, numWarnings, [...new Set(messages.map(x => x.code))]);
    if (numErrors || numWarnings) process.exitCode = 1;
  }
}
check().catch(err => {console.error(err); process.exitCode = 1;});
