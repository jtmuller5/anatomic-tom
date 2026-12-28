/** Real-browser checks against the built viewer with the fixture data. */
import { readFileSync } from "node:fs";
import { gunzipSync, gzipSync } from "node:zlib";
import { expect, test, type Page } from "@playwright/test";

let errors: string[] = [];

test.beforeEach(async ({ page }) => {
  errors = [];
  page.on("console", (m) => (m.type() === "error" || m.type() === "warning") && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(e.message));
});

test.afterEach(() => {
  // Chromium's own notes about software GL are not the app's.
  expect(errors.filter((e) => !/GPU stall|swiftshader|software WebGL/i.test(e))).toEqual([]);
});

type Point = { x: number; y: number };
const debug = <T>(page: Page, script: string) => page.evaluate(`window.atlasDebug.${script}`) as Promise<T>;

async function open(page: Page, theme: "light" | "dark" = "light", largeText = false) {
  await page.emulateMedia({ colorScheme: theme });
  await page.goto("/?data=fixtures");
  if (largeText) await page.addStyleTag({ content: "html { font-size: 130% }" });
  await page.waitForFunction("window.atlasDebug?.ready()");
}

const sheet = (page: Page) => page.getByRole("dialog", { name: "Find and filter" });
const panel = (page: Page) => page.getByRole("complementary", { name: "Muscle details" });

async function pick(page: Page, query: string, name: string) {
  await page.getByRole("button", { name: "Find and filter" }).click();
  await sheet(page).getByRole("searchbox").fill(query);
  await sheet(page).getByRole("button", { name }).first().click();
  await expect(panel(page)).toBeVisible();
}

async function noSideScroll(page: Page) {
  const wide = await page.evaluate(() =>
    [...document.querySelectorAll<HTMLElement>("body, header, #panel, dialog[open] .sheet, button, dl")]
      .filter((e) => e.offsetParent !== null || e.tagName === "BODY")
      .filter((e) => e.scrollWidth > e.clientWidth + 1 || e.getBoundingClientRect().right > innerWidth + 1)
      .map((e) => `${e.tagName}#${e.id}.${e.className} ${e.scrollWidth}>${e.clientWidth}`));
  expect(wide).toEqual([]);
}

async function tapMuscle(page: Page, hasTouch: boolean, id: string, side = "left") {
  const point = await debug<Point>(page, `screenPoint("${id}", "${side}")`);
  if (hasTouch) await page.touchscreen.tap(point.x, point.y);
  else await page.mouse.click(point.x, point.y);
}

for (const theme of ["light", "dark"] as const) {
  for (const largeText of [false, true]) {
    const tag = `${theme}${largeText ? "-large" : ""}`;
    test(`screens fit, ${tag}`, async ({ page }, info) => {
      const shot = (name: string) => page.screenshot({ path: `screenshots/${info.project.name}-${tag}-${name}.png` });
      await open(page, theme, largeText);
      await expect(page.locator("#subtitle")).toHaveText("Fixtures only, not real anatomy");
      await noSideScroll(page);
      await shot("1-body");

      await page.getByRole("button", { name: "Find and filter" }).click();
      await noSideScroll(page);
      await shot("2-sheet");
      await sheet(page).getByText("Regions").click();
      await sheet(page).getByText("Layers and appearance").click();
      await sheet(page).getByText("Sources and credits").click();
      await expect(sheet(page).getByText("Made up for testing. Not anatomy.")).toBeVisible();
      await noSideScroll(page);
      await shot("3-sheet-open");
      await sheet(page).getByRole("button", { name: "Done" }).click();

      await pick(page, "fixturae a", "Fixture muscle A");
      await noSideScroll(page);
      await shot("4-detail");
      await panel(page).getByRole("button", { name: "Show movement" }).first().click();
      const play = panel(page).getByRole("button", { name: "Play" });
      // The sticky title must not sit on top of the player.
      await play.click({ trial: true });
      await panel(page).getByRole("slider", { name: "Frame" }).fill("60");
      await noSideScroll(page);
      await shot("5-movement");
      await panel(page).getByRole("heading", { name: "Sources" }).scrollIntoViewIfNeeded();
      await shot("6-sources");

      await pick(page, "very long", "Fixture muscle C");
      await noSideScroll(page);
      await shot("7-empty");
    });
  }
}

test("tap selects, a drag does not, and missing data is said plainly", async ({ page, hasTouch }) => {
  await open(page);
  await tapMuscle(page, !!hasTouch, "fixture_muscle_a");
  await expect(panel(page).getByRole("heading", { level: 2 })).toContainText("Fixture muscle A");
  expect((await debug<unknown[]>(page, "markers()")).length).toBe(4);
  await panel(page).getByRole("button", { name: "Close" }).click();
  await expect(panel(page)).toBeHidden();

  // The stage grows back when the panel closes. Wait for the camera to hear of it.
  await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
  const start = await debug<Point>(page, `screenPoint("fixture_muscle_a", "left")`);
  const before = await debug(page, "camera()");
  // The shape's middle can sit just past the edge of a narrow screen.
  const x = Math.min(start.x, page.viewportSize()!.width - 8);
  await page.mouse.move(x, start.y);
  await page.mouse.down();
  await page.mouse.move(x - 80, start.y, { steps: 5 });
  await page.mouse.up();
  expect(await debug(page, "camera()")).not.toEqual(before);
  await expect(panel(page)).toBeHidden();

  await pick(page, "very long", "Fixture muscle C");
  for (const text of ["No 3D shape for this muscle yet", "No origin recorded", "No insertion recorded",
                      "No action recorded", "No Latin name recorded", "Not recorded"]) {
    await expect(panel(page).getByText(text, { exact: false }).first()).toBeVisible();
  }
  await pick(page, "musculus fixturae b", "Fixture muscle B");
  await expect(panel(page)).toContainText("Its parts are highlighted");
  await expect(panel(page)).toContainText("No coordinates, so no marker");
  await panel(page).getByRole("button", { name: "Why no movement" }).click();
  await expect(panel(page)).toContainText("Extension: no bone movement to show. Made up: nothing to show.");
});

test("a movement plays, pauses and scrubs", async ({ page }) => {
  await open(page);
  await pick(page, "fixture muscle a", "Fixture muscle A");
  const rest = await debug<number[][]>(page, "markers()");
  await panel(page).getByRole("button", { name: "Show movement" }).first().click();
  const slider = panel(page).getByRole("slider", { name: "Frame" });
  await panel(page).getByRole("button", { name: "Play" }).click();
  await expect.poll(async () => Number(await slider.inputValue())).toBeGreaterThan(3);
  await panel(page).getByRole("button", { name: "Pause" }).click();
  const paused = await slider.inputValue();
  await page.waitForTimeout(300);
  expect(await slider.inputValue()).toBe(paused);
  await panel(page).getByRole("combobox", { name: "Speed" }).selectOption("2");
  await slider.fill("60");
  await expect(panel(page)).toContainText("Frame 60 of 60, 90°");
  const bent = await debug<number[][]>(page, "markers()");
  // The insertions ride on the radius and come forward; the origins stay put.
  expect(bent.slice(0, 2)).toEqual(rest.slice(0, 2));
  expect(bent[2]![2]!).toBeGreaterThan(rest[2]![2]!);
  await panel(page).getByRole("button", { name: "Close" }).click();
});

test("filters, layers and the theme", async ({ page, hasTouch }) => {
  await open(page);
  await page.getByRole("button", { name: "Find and filter" }).click();
  await sheet(page).getByText("Regions").click();
  await sheet(page).getByRole("button", { name: "Abdomen" }).click();
  await expect(sheet(page).getByRole("status")).toHaveText("1 of 4 muscles");
  await expect(page.locator("#badge")).toHaveText("1");
  await sheet(page).getByRole("button", { name: "Done" }).click();
  await tapMuscle(page, !!hasTouch, "fixture_muscle_a"); // filtered out, so nothing to hit
  await expect(panel(page)).toBeHidden();

  await page.getByRole("button", { name: "Find and filter" }).click();
  await sheet(page).getByText("Layers and appearance").click();
  await sheet(page).getByRole("button", { name: "Reset filters and layers" }).click();
  await expect(page.locator("#badge")).toBeHidden();
  await sheet(page).getByText("Layers and appearance").click();
  await sheet(page).getByRole("group", { name: "Muscles" }).getByRole("button", { name: "Hide" }).click();
  await sheet(page).getByRole("button", { name: "Dark" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await sheet(page).getByRole("button", { name: "Done" }).click();
  await tapMuscle(page, !!hasTouch, "fixture_muscle_a");
  await expect(panel(page)).toBeHidden();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});

test("two fingers zoom and move without selecting", async ({ page, hasTouch }) => {
  test.skip(!hasTouch, "touch only");
  await open(page);
  const cdp = await page.context().newCDPSession(page);
  const box = (await page.locator("canvas").boundingBox())!;
  const [x, y] = [box.x + box.width / 2, box.y + box.height / 2];
  const touch = (type: string, points: [number, number][]) => cdp.send("Input.dispatchTouchEvent", {
    type: type as "touchStart", touchPoints: points.map(([px, py], id) => ({ x: px, y: py, id })),
  });
  type Camera = { position: number[]; target: number[] };
  const distance = (c: Camera) => Math.hypot(...c.position.map((v, i) => v - c.target[i]!));
  const before = await debug<Camera>(page, "camera()");
  await touch("touchStart", [[x - 30, y], [x + 30, y]]);
  for (let step = 1; step <= 6; step++) {
    await touch("touchMove", [[x - 30 - step * 10, y + step * 8], [x + 30 + step * 10, y + step * 8]]);
  }
  await touch("touchEnd", []);
  const after = await debug<Camera>(page, "camera()");
  expect(distance(after)).toBeLessThan(distance(before));
  expect(after.target).not.toEqual(before.target);
  await expect(panel(page)).toBeHidden();
  await page.getByRole("button", { name: "Whole body" }).click();
  expect((await debug<Camera>(page, "camera()")).target).toEqual(before.target);
});

test("wheel zooms and right drag pans", async ({ page, hasTouch }) => {
  test.skip(!!hasTouch, "mouse only");
  await open(page);
  const before = await debug<{ position: number[]; target: number[] }>(page, "camera()");
  await page.mouse.move(400, 400);
  await page.mouse.wheel(0, -300);
  await expect.poll(async () => (await debug<typeof before>(page, "camera()")).position[2]!).toBeLessThan(before.position[2]!);
  await page.mouse.down({ button: "right" });
  await page.mouse.move(500, 450, { steps: 5 });
  await page.mouse.up({ button: "right" });
  expect((await debug<typeof before>(page, "camera()")).target).not.toEqual(before.target);
  await expect(panel(page)).toBeHidden();
});

test("a shape that fails to load is reported", async ({ page }) => {
  const atlas = JSON.parse(readFileSync("dist/data/fixtures/atlas.json", "utf8"));
  const [offset, length] = atlas.packs.muscles.entries["meshes/muscle_a_left.glb"];
  const bytes = gunzipSync(readFileSync("dist/data/fixtures/muscles.pack.bin"));
  bytes.fill(0, offset, offset + length);
  await page.route("**/fixtures/muscles.pack.bin",
    (route) => route.fulfill({ status: 200, body: gzipSync(bytes) }));
  await open(page);
  await expect(page.locator("#stage-message")).toHaveText("Some 3D shapes failed to load");
  await pick(page, "fixture muscle a", "Fixture muscle A");
  await expect(panel(page)).toContainText("failed to load");
  errors = errors.filter((e) => !e.startsWith("could not load"));
});

test("computed patches mark the bone, say how sure they are, and ride with it", async ({ page }) => {
  await open(page);
  await pick(page, "fixture muscle a", "Fixture muscle A");
  await expect(panel(page)).toContainText("Marked on the body, computed by us");
  await expect(panel(page)).toContainText("Marked on the body, approximate, computed by us");
  type Mark = { at: number[]; origin: boolean };
  const rest = await debug<Mark[]>(page, "patches()");
  expect(rest.map((p) => p.origin)).toEqual([true, false]);
  await panel(page).getByRole("button", { name: "Show movement" }).first().click();
  await panel(page).getByRole("slider", { name: "Frame" }).fill("60");
  const bent = await debug<Mark[]>(page, "patches()");
  // The one on the radius comes forward with it; the one on the humerus stays.
  expect(bent[0]!.at).toEqual(rest[0]!.at);
  expect(bent[1]!.at[2]!).toBeGreaterThan(rest[1]!.at[2]!);
  await noSideScroll(page);
  await panel(page).getByRole("button", { name: "Close" }).click();
  await expect.poll(() => debug<Mark[]>(page, "patches()")).toEqual([]);
});
