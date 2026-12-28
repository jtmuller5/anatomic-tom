// The Khronos glTF validator on each file: node tools/validate_glb.mjs <file.glb>...
// Prints one JSON line per file; exits 1 if any has an error.
import { readFile } from "node:fs/promises";
import validator from "gltf-validator";

let bad = false;
for (const path of process.argv.slice(2)) {
  const report = await validator.validateBytes(new Uint8Array(await readFile(path)), { maxIssues: 0 });
  const { numErrors, numWarnings, numInfos, messages } = report.issues;
  bad ||= numErrors > 0;
  const codes = [...new Set(messages.filter((m) => m.severity < 2).map((m) => m.code))];
  console.log(JSON.stringify({ path, errors: numErrors, warnings: numWarnings, infos: numInfos, codes }));
}
process.exit(bad ? 1 : 0);
