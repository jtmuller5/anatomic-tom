/** The served site is dist/ and nothing else: no project file can be read by path. */
import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import { get } from "node:http";
import { resolve } from "node:path";

const root = resolve(import.meta.dirname, "../..");

/** A request whose path is sent as written, without the tidying a browser does. */
const fetchRaw = (port: string, path: string) => new Promise<string>((done, fail) => {
  get({ host: "127.0.0.1", port, path }, (response) => {
    let body = "";
    response.on("data", (chunk) => (body += chunk));
    response.on("end", () => done(body));
  }).on("error", fail);
});

test("no path reaches a file outside dist", async ({}, info) => {
  test.skip(info.project.name !== "desktop", "the same server for every screen");
  const port = process.env.ATLAS_TEST_PORT!;
  const files = ["package.json", "README.md", "data/canonical/muscles.csv", "web/src/main.ts", ".gitignore"];
  for (const file of files) {
    const start = readFileSync(resolve(root, file), "utf8").slice(0, 60);
    for (const path of [`/${file}`, `/../${file}`, `/%2e%2e/${file}`, `/..%2f${file}`, `/assets/../../${file}`,
      `/assets/..%2f..%2f${file}`, `/@fs${root}/${file}`, `${root}/${file}`, `/@fs/../${file}`]) {
      expect(await fetchRaw(port, path), path).not.toContain(start);
    }
  }
  expect(await fetchRaw(port, "/")).toContain("<title>anatomic-tom</title>");
});
