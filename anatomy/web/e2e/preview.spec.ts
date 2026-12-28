/** Real-browser checks of the shape preview: the BodyParts3D bones and muscles. */
import { readFileSync } from "node:fs";
import { expect, test, type Page } from "@playwright/test";

// The exact credit each release's licence page asks for.
const CREDIT_3_0 = "BodyParts3D, Copyright© The Database Center for Life Science, licensed under CC BY 4.0";
const CREDIT_4_0 =
  "BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International";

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

type Box = [number[], number[]];
const debug = <T>(page: Page, script: string) => page.evaluate(`window.atlasDebug.${script}`) as Promise<T>;
const sheet = (page: Page) => page.getByRole("dialog", { name: "Find and filter" });
const panel = (page: Page) => page.getByRole("complementary", { name: "Muscle details" });

async function open(page: Page, theme: "light" | "dark" = "light") {
  await page.emulateMedia({ colorScheme: theme });
  await page.goto("/");
  await page.waitForFunction("window.atlasDebug?.ready()", undefined, { timeout: 60_000 });
  await expect(page.locator("#stage-message")).toBeHidden();
}

test("shows the whole body and says how much is written", async ({ page }) => {
  await open(page);
  await expect(page.locator("#subtitle")).toHaveText(/^(\d+ of \d+ muscles written|\d+ muscles and parts)$/);
  expect(await debug<number>(page, "parts()")).toBeGreaterThan(500);
  // The body's left is +X, checked on what the viewer actually drew.
  for (const bone of ["femur", "humerus", "scapula", "tibia"]) {
    const left = await debug<number[]>(page, `centre("${bone}", "left")`);
    const right = await debug<number[]>(page, `centre("${bone}", "right")`);
    expect(left[0]!, bone).toBeGreaterThan(0.02);
    expect(right[0]!, bone).toBeLessThan(-0.02);
  }
});

test("front, back, sides and close-ups", async ({ page }, info) => {
  for (const theme of ["light", "dark"] as const) {
    await open(page, theme);
    const shot = (name: string) =>
      page.screenshot({ path: `screenshots/preview-${info.project.name}-${theme}-${name}.png` });
    for (const [name, turn] of [["front", 0], ["left", 90], ["back", 180], ["right", 270]] as const) {
      await debug(page, `look(${turn})`);
      await shot(name);
    }
    const close = async (name: string, ids: string[], side: string, turn: number) => {
      const box = await debug<Box>(page, `box(${JSON.stringify(ids)}, "${side}")`);
      await debug(page, `look(${turn}, ${JSON.stringify(box)})`);
      await shot(name);
    };
    const hand = ["metacarpals", "hand_phalanges", "capitate", "lunate", "scaphoid", "pisiform"];
    await close("hand-front", hand, "left", 0);
    await close("hand-back", hand, "left", 180);
    await close("foot", ["calcaneus", "talus", "metatarsals", "foot_phalanges"], "left", 40);
    await close("face", ["frontal", "mandible"], "mid", 0);
    await close("face-side", ["frontal", "mandible"], "mid", 60);
  }
});

test("a shape can be found, tapped and credited", async ({ page, hasTouch }, info) => {
  await open(page);
  await page.getByRole("button", { name: "Find and filter" }).click();
  // One of the few shapes no record names.
  await sheet(page).getByRole("searchbox").fill("left adductor minimus");
  await sheet(page).getByRole("button", { name: /left adductor minimus/i }).click();
  await expect(panel(page)).toContainText("No muscle record yet");
  await expect(panel(page)).toContainText(/FMA\d+/);
  await expect(panel(page)).toContainText(CREDIT_3_0);
  await page.screenshot({ path: `screenshots/preview-${info.project.name}-light-picked.png` });

  await panel(page).getByRole("button", { name: "Close" }).click();
  await expect(panel(page)).toBeHidden();
  await debug(page, "look(0)");
  // Tap the same muscle on the body itself.
  const atlas = JSON.parse(readFileSync("dist/data/atlas/atlas.json", "utf8"));
  const file = atlas.shapes.find((s: { name: string }) => s.name.toLowerCase() === "right rectus femoris").file;
  const point = await debug<{ x: number; y: number }>(page, `screenPoint("${file}", "right")`);
  if (hasTouch) await page.touchscreen.tap(point.x, point.y);
  else await page.mouse.click(point.x, point.y);
  // Sartorius crosses in front of it, so either one may be what is under the finger.
  await expect(panel(page).getByRole("heading", { level: 2 })).toContainText(/rectus femoris|sartorius/i);

  await page.getByRole("button", { name: "Find and filter" }).click();
  await sheet(page).getByText("Sources and credits").click();
  // The computed patches are made from these shapes, so their source repeats the credit.
  await expect(sheet(page).getByText(CREDIT_3_0).first()).toBeVisible();
  await expect(sheet(page).getByText(CREDIT_4_0)).toBeVisible();
  await expect(sheet(page)).toContainText("Modified:");
  await page.screenshot({ path: `screenshots/preview-${info.project.name}-light-credits.png` });
});

test("a written muscle shows its record on the real body", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "Find and filter" }).click();
  await sheet(page).getByRole("searchbox").fill("deltoid");
  await sheet(page).getByRole("button", { name: /^Deltoid muscle/ }).click();
  await expect(panel(page).getByRole("heading", { level: 2 })).toContainText("Deltoid muscle");
  await expect(panel(page)).toContainText("acromion");
  await expect(panel(page)).toContainText("Nerve");
  // The source splits it into three parts, so those are what light up.
  await expect(panel(page)).toContainText("Its parts are highlighted");
  await page.screenshot({ path: `screenshots/atlas-${test.info().project.name}-deltoid.png` });
});

test("a muscle can be tapped where a movement has carried it", async ({ page }, info) => {
  test.skip(info.project.name !== "desktop", "the maths does not depend on the screen");
  await page.goto("/");
  await page.waitForFunction(
    () => (window as unknown as { atlasDebug?: { ready(): boolean } }).atlasDebug?.ready(), null, { timeout: 90_000 });
  const run = <T>(code: string) => page.evaluate(`window.atlasDebug.${code}`) as Promise<T>;
  // Knee half bent, seen from the left: the calf is then far behind where it rests.
  await run('pose("knee", "flexion", 0.5, "both")');
  await run("look(90)");
  await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
  // Just behind the upper shin bone.
  const [x, y, z] = await run<number[]>('centre("tibia", "left")');
  const moved = await run<number[]>(`where("tibia", "left", [${x}, ${y! + 0.07}, ${z! - 0.05}])`);
  const point = await run<{ x: number; y: number }>(`screen([${moved}])`);
  await page.mouse.click(point.x, point.y);
  // Only muscles of the lower leg are there now.
  await expect(page.getByRole("complementary", { name: "Muscle details" }).getByRole("heading", { level: 2 }))
    .toContainText(/tibial|fibular|gastrocnemius|soleus|digitorum|hallucis|popliteus|plantaris/i);
});

test("the longest muscle name leaves room for its movement, in large text", async ({ page }) => {
  await page.setViewportSize({ width: 340, height: 800 });
  await open(page);
  await page.addStyleTag({ content: "html { font-size: 130% }" });
  await page.getByRole("button", { name: "Find and filter" }).click();
  await sheet(page).getByRole("searchbox").fill("ventral parts of lateral intertransversarii");
  await sheet(page).getByRole("button", { name: "Ventral parts of lateral intertransversarii" }).first().click();
  const close = panel(page).getByRole("button", { name: "Close" });
  for (const button of ["Show movement", "Why no movement"]) {
    await panel(page).getByRole("button", { name: button }).first().click();
    const shown = panel(page).locator(button === "Show movement" ? ".player" : ".why");
    await expect(shown).toBeVisible();
    // The name stays pinned, two lines at most, and hides nothing of what was opened.
    await expect(close).toBeInViewport();
    const head = (await panel(page).locator(".panel-head").boundingBox())!;
    const under = (await shown.boundingBox())!;
    expect(head.height).toBeLessThan(120);
    expect(under.y).toBeGreaterThanOrEqual(head.y + head.height - 1);
    await page.screenshot({ path: `screenshots/long-name-${button.replace(/ /g, "-")}.png` });
  }
});

test("a movement that only lights up still cites the source's range", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "Find and filter" }).click();
  await sheet(page).getByRole("searchbox").fill("dorsal interossei of hand");
  await sheet(page).getByRole("button", { name: /dorsal interossei/i }).first().click();
  await panel(page).locator("li.action", { hasText: "Abduction" })
    .getByRole("button", { name: "Why no movement" }).first().click();
  await expect(panel(page).locator(".why")).toContainText(/Range in the source: 41\.9°\[\d+\]/);
});

test("a muscle of head and neck offers both, and a head movement turns the head on the neck", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "Find and filter" }).click();
  await sheet(page).getByRole("searchbox").fill("splenius capitis");
  await sheet(page).getByRole("button", { name: /^Splenius capitis/i }).first().click();
  for (const joint of ["of the head on the neck", "of the neck"]) {
    await expect(panel(page).locator("li.action", { hasText: new RegExp(`Extension(\\[\\d+\\])? ${joint}`, "i") })
      .getByRole("button", { name: "Show movement" })).toBeVisible();
  }
  const where = (bone: string) => debug<number[]>(page, `where("${bone}", "mid")`);
  const rest = { skull: await where("frontal"), atlas: await where("cervical_vertebra_1") };
  await debug(page, `pose("atlanto_occipital", "extension", 1, "left")`);
  expect(await where("frontal")).not.toEqual(rest.skull);
  expect(await where("cervical_vertebra_1")).toEqual(rest.atlas);
});

test("every everyday name lists its muscles, main ones first", async ({ page }, info) => {
  test.skip(info.project.name !== "phone-340", "the same list on every screen");
  await open(page);
  await page.getByRole("button", { name: "Find and filter" }).click();
  const aliases = JSON.parse(readFileSync("vocab/aliases.json", "utf8")) as
    { names: string[]; muscles: string[]; note?: string }[];
  const box = sheet(page).getByRole("searchbox");
  const listed = () => sheet(page).locator("button.result").evaluateAll(
    (buttons) => buttons.map((b) => (b as HTMLElement).dataset["id"]));
  for (const alias of aliases) {
    for (const name of alias.names) {
      await box.fill(name);
      expect((await listed()).slice(0, alias.muscles.length), name).toEqual(alias.muscles);
      if (alias.note) await expect(sheet(page)).toContainText(alias.note);
    }
  }
  // As people type it, and as training areas are written.
  await box.fill("  Rear-Delts ");
  expect((await listed())[0]).toBe("scapular_spinal_part_of_deltoid_muscle");
  await box.fill("hip_flexors");
  expect((await listed())[0]).toBe("psoas_major");
  await box.fill("lats");
  await page.screenshot({ path: "screenshots/search-lats.png" });
});
