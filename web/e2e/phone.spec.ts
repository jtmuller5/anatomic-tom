/** What a test with a phone found (the numbers are its fault numbers), kept fixed. */
import { expect, test, type Page } from "@playwright/test";

let errors: string[] = [];

test.beforeEach(async ({ page }) => {
  errors = [];
  page.on("console", (m) => (m.type() === "error" || m.type() === "warning") && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(e.message));
});

test.afterEach(({}, info) => {
  // One test cuts the connection on purpose, which the browser and the app both report.
  const expected = info.title.startsWith("7:") ? /ERR_FAILED|no attachment marks/ : /$^/;
  expect(errors.filter((e) => !/GPU stall|swiftshader|software WebGL/i.test(e) && !expected.test(e))).toEqual([]);
});

type Point = [number, number, number];
type Camera = { position: Point; target: Point };
const debug = <T>(page: Page, script: string) => page.evaluate(`window.atlasDebug.${script}`) as Promise<T>;
const sheet = (page: Page) => page.getByRole("dialog", { name: "Find and filter" });
const panel = (page: Page) => page.getByRole("complementary", { name: "Muscle details" });
const heading = (page: Page) => panel(page).getByRole("heading", { level: 2 });
const view = (page: Page, name: string) => page.getByRole("group", { name: "View" }).getByRole("button", { name });
const frames = (page: Page) =>
  page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));

async function open(page: Page, address = "") {
  await page.goto(`/${address}`);
  await page.waitForFunction("window.atlasDebug?.ready()", undefined, { timeout: 60_000 });
}

async function search(page: Page, query: string) {
  await page.getByRole("button", { name: "Find and filter" }).click();
  await sheet(page).getByRole("searchbox").fill(query);
  await sheet(page).locator("button.result").first().click();
}

/** How far round the body the camera is, in degrees: 0 in front, 90 at its left. */
async function turned(page: Page) {
  const { position, target } = await debug<Camera>(page, "camera()");
  return Math.round(Math.atan2(position[0] - target[0], position[2] - target[2]) * 180 / Math.PI);
}
const away = ({ position, target }: Camera) => Math.hypot(...position.map((v, i) => v - target[i]!));

async function tapOn(page: Page, hasTouch: boolean, id: string, side: string, forward = 0.02) {
  const centre = await debug<Point>(page, `centre("${id}", "${side}")`);
  const at = await debug<{ x: number; y: number }>(page,
    `screen([${centre[0]}, ${centre[1]}, ${centre[2] + forward}])`);
  if (hasTouch) await page.touchscreen.tap(at.x, at.y);
  else await page.mouse.click(at.x, at.y);
}

test("2: tapping the six-pack opens rectus abdominis, and stays facing it", async ({ page, hasTouch }) => {
  await open(page);
  for (const side of ["left", "right"]) {
    await tapOn(page, !!hasTouch, "rectus_abdominis_muscle", side);
    await expect(heading(page)).toContainText("Rectus abdominis");
    await frames(page);
    // The panel moves the view buttons under the finger: the tap must not press one.
    expect(await turned(page)).toBe(0);
    await panel(page).getByRole("button", { name: "Close" }).click();
    await view(page, "Whole body").click();
  }
});

test("2: Uncover and Hide reach a muscle under another, and one tap brings all back", async ({ page }) => {
  await open(page);
  const all = (await debug<string[]>(page, "shown()")).length;
  await search(page, "rhomboid major");
  await panel(page).getByRole("button", { name: "Uncover" }).click();
  const showAll = page.getByRole("button", { name: "Show all muscles" });
  await expect(showAll).toBeVisible();
  await showAll.click();
  await expect(showAll).toBeHidden();
  await panel(page).getByRole("button", { name: "Hide it" }).click();
  await expect(panel(page)).toBeHidden();
  expect((await debug<string[]>(page, "shown()")).length).toBeLessThan(all);
  await showAll.click();
  expect((await debug<string[]>(page, "shown()")).length).toBe(all);
});

test("2: with the muscle over it hidden, a tap opens the one beneath", async ({ page, hasTouch }) => {
  await open(page, "#m=ascending_part_of_trapezius_muscle");
  await panel(page).getByRole("button", { name: "Hide it" }).click();
  await view(page, "Back").click();
  // Where the two parts of the trapezius lay over the rhomboid.
  await tapOn(page, !!hasTouch, "rhomboid_major_muscle", "left", -0.02);
  await expect(heading(page)).toContainText(/rhomboid major/i);
});

test("3: a shrug lifts the arms without swinging them out", async ({ page }, info) => {
  test.skip(info.project.name !== "desktop", "the maths does not depend on the screen");
  await open(page);
  for (const movement of ["elevation", "protraction", "retraction", "upward_rotation"]) {
    for (const side of ["left", "right"]) {
      const at = async (amount: number) => {
        await debug(page, `pose("scapulothoracic", "${movement}", ${amount}, "both")`);
        const elbow = await debug<Point>(page, `where("ulna", "${side}")`);
        const top = await debug<Point>(page, `where("humerus", "${side}")`);
        return Math.atan2(Math.abs(elbow[0] - top[0]), top[1] - elbow[1]) * 180 / Math.PI;
      };
      expect(Math.abs(await at(1) - await at(0)), `${side} ${movement}`).toBeLessThan(5);
    }
  }
});

for (const size of ["", "130%"]) {
  test(`6: a phone held sideways shows the body and the player, ${size || "normal"} text`, async ({ page }) => {
    await page.setViewportSize({ width: 740, height: 360 });
    await open(page);
    if (size) await page.addStyleTag({ content: `html { font-size: ${size} }` });
    await search(page, "brachialis");
    await panel(page).getByRole("button", { name: "Show movement" }).first().click();
    await expect(panel(page).getByRole("button", { name: "Play" })).toBeInViewport({ ratio: 1 });
    await expect(panel(page).getByRole("button", { name: "Close" })).toBeInViewport({ ratio: 1 });
    const stage = (await page.locator("#stage canvas").boundingBox())!;
    expect(stage.height).toBeGreaterThan(220);
    expect(stage.width).toBeGreaterThan(300);
    for (const button of await page.getByRole("group", { name: "View" }).getByRole("button").all()) {
      const box = (await button.boundingBox())!;
      expect(box.height).toBeGreaterThanOrEqual(44);
      expect(box.width).toBeGreaterThanOrEqual(44);
    }
  });
}

test("7: marks that fail to load are reported as that, and tried again", async ({ page }) => {
  await page.route("**/attachments/**", (route) => route.abort());
  await open(page);
  await search(page, "biceps brachii muscle");
  await expect(panel(page)).toContainText("The marks failed to load");
  await expect(panel(page)).not.toContainText("so no marker");
  await page.unroute("**/attachments/**");
  await panel(page).getByRole("button", { name: "Close" }).click();
  await search(page, "biceps brachii muscle");
  await expect(panel(page)).toContainText("computed by us");
});

test("8: a picked muscle comes closer and faces us, and bending is seen from the side", async ({ page }) => {
  await open(page);
  const whole = away(await debug<Camera>(page, "camera()"));
  await search(page, "biceps brachii muscle");
  await frames(page);
  expect(away(await debug<Camera>(page, "camera()"))).toBeLessThan(whole * 0.6);
  expect(await turned(page)).toBe(0);
  await search(page, "gluteus maximus");
  await frames(page);
  expect(Math.abs(await turned(page))).toBe(180);
  await search(page, "brachialis");
  await panel(page).getByRole("button", { name: "Show movement" }).first().click();
  await frames(page);
  expect(Math.abs(await turned(page))).toBe(90);
});

test("the view buttons turn the body to each side", async ({ page }) => {
  await open(page);
  for (const [name, degrees] of [["Back", 180], ["The body's left side", 90], ["The body's right side", -90],
    ["Front", 0]] as const) {
    await view(page, name).click();
    const now = await turned(page);
    expect(degrees === 180 ? Math.abs(now) : now, name).toBe(degrees);
  }
});

test("9: Back closes the sheet or the muscle, and a reload or a link keeps it", async ({ page }) => {
  await open(page);
  const at = () => new URL(page.url()).hash;
  await page.getByRole("button", { name: "Find and filter" }).click();
  await page.goBack();
  await expect(sheet(page)).toBeHidden();
  await search(page, "deltoid muscle");
  await expect(heading(page)).toContainText(/deltoid/i);
  expect(at()).toContain("deltoid");
  await page.reload();
  await page.waitForFunction("window.atlasDebug?.ready()", undefined, { timeout: 60_000 });
  await expect(heading(page)).toContainText(/deltoid/i);
  // A second muscle takes the first one's place: one Back returns to the body.
  await search(page, "soleus");
  await expect(heading(page)).toContainText("Soleus");
  await page.goBack();
  await expect(panel(page)).toBeHidden();
  expect(at()).toBe("");
  await expect(page.locator("#subtitle")).toBeVisible();
  // Close is as good as Back, and a linked muscle closes without leaving.
  await page.goto("about:blank");
  await open(page, "#m=soleus_muscle");
  await expect(heading(page)).toContainText("Soleus");
  await panel(page).getByRole("button", { name: "Close" }).click();
  await expect(panel(page)).toBeHidden();
  expect(at()).toBe("");
});

// The reason itself is in the attachment data; this holds the viewer to showing it as delivered.
test("10: the reason an end has no mark is shown word for word", async ({ page }) => {
  const reason = "A made up reason: the shape has no tendon.";
  await page.route("**/attachments/soleus_muscle.json", (route) => route.fulfill({
    json: { patches: [], none: [{ side: "left", role: "insertion", entry: 0, reason }] },
  }));
  await open(page);
  await search(page, "soleus muscle");
  await expect(panel(page)).toContainText(reason);
  await expect(panel(page)).not.toContainText("Not marked:");
});

test("one approximate patch makes its whole line approximate", async ({ page }) => {
  await page.route("**/attachments/soleus_muscle.json", async (route) => {
    const response = await route.fetch();
    const marks = await response.json();
    const line = marks.patches.filter((p: { role: string; entries: number[] }) =>
      p.role === "origin" && p.entries.includes(0));
    expect(line.length).toBeGreaterThan(1);
    line.forEach((p: { confidence: string }, i: number) => { p.confidence = i ? "high" : "low"; });
    await route.fulfill({ response, json: marks });
  });
  await open(page);
  await search(page, "soleus muscle");
  await expect(panel(page)).toContainText("Marked on the body, approximate, computed by us");
});

test("11: the credit is in sight, and each work is listed once below the results", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "Find and filter" }).click();
  await expect(sheet(page).locator(".credit")).toContainText("BodyParts3D");
  await expect(sheet(page).locator(".credit")).toBeInViewport();
  await sheet(page).getByRole("button", { name: "All sources" }).click();
  const works = sheet(page).locator("#credits > ul > li");
  await expect(works.first()).toBeInViewport();
  expect(await works.count()).toBeLessThan(60);
  await expect(sheet(page).locator("#credits")).toContainText(/Gray, Anatomy.*passages/);
  const below = await page.evaluate(() => !!(document.querySelector(".sheet ul.plain")!
    .compareDocumentPosition(document.querySelector("#credits")!) & Node.DOCUMENT_POSITION_FOLLOWING));
  expect(below).toBe(true);
});

test("13: joints and attachments are in plain words", async ({ page }) => {
  await open(page);
  await search(page, "trapezius muscle");
  await expect(panel(page)).toContainText(/of the shoulder blade \(scapulothoracic\)/);
  await expect(panel(page)).toContainText("Attaches to:");
  await expect(panel(page)).not.toContainText("Bone:");
  await expect(panel(page)).not.toContainText(/at scapulothoracic/i);
});

test("search finds the body's areas", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "Find and filter" }).click();
  for (const name of ["back", "upper back", "mid back", "arms", "legs", "thighs", "hips", "shins",
    "quadriceps femoris", "erector spinae", "iliopsoas", "peroneals", "sixpack"]) {
    await sheet(page).getByRole("searchbox").fill(name);
    await expect(sheet(page).locator("button.result").first(), name).toBeVisible();
  }
});

test("Play waits, and says so, until the muscles can follow", async ({ page }) => {
  await open(page, "?hold-muscles");
  await search(page, "brachialis");
  await panel(page).getByRole("button", { name: "Show movement" }).first().click();
  const play = panel(page).getByRole("button", { name: "Play" });
  await expect(play).toBeDisabled();
  await expect(panel(page).getByRole("slider", { name: "Frame" })).toBeDisabled();
  await expect(panel(page)).toContainText("Getting the muscles ready");
  await debug(page, "release()");
  await expect(play).toBeEnabled({ timeout: 60_000 });
  await expect(panel(page)).not.toContainText("Getting the muscles ready");
});

test("3: the view buttons sit on one row at 320 px with large text", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await open(page);
  await page.addStyleTag({ content: "html { font-size: 130% }" });
  await search(page, "latissimus dorsi");
  await panel(page).getByRole("button", { name: "Hide it" }).waitFor();
  const boxes = [];
  for (const button of await page.getByRole("group", { name: "View" }).getByRole("button").all()) {
    boxes.push((await button.boundingBox())!);
  }
  expect(new Set(boxes.map((b) => Math.round(b.y))).size).toBe(1);
  for (const box of boxes) {
    expect(box.width).toBeGreaterThanOrEqual(44);
    expect(box.height).toBeGreaterThanOrEqual(44);
    expect(box.x).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width).toBeLessThanOrEqual(320);
  }
  const stage = (await page.locator("#stage canvas").boundingBox())!;
  expect(boxes[0]!.height).toBeLessThan(stage.height / 3);
});

test("a link to an unknown muscle is cleaned, and Back stays in the app", async ({ page }) => {
  await open(page);
  await page.goto("about:blank");
  await page.goto("./#m=no_such_muscle");
  await expect(page.locator("#subtitle")).toContainText("muscles");
  await expect.poll(() => new URL(page.url()).hash).toBe("");
  await expect(panel(page)).toBeHidden();
  await search(page, "soleus muscle");
  await page.goBack();
  await expect(panel(page)).toBeHidden();
  expect(page.url()).not.toBe("about:blank");
  // The same when the name is typed into the address while the app is open.
  await page.evaluate(() => { location.hash = "m=%E0%A4%A"; });
  await expect.poll(() => new URL(page.url()).hash).toBe("");
});

test("why marks are approximate is said once for the muscle", async ({ page }) => {
  await open(page);
  await search(page, "vastus lateralis");
  await expect(panel(page)).toContainText("approximate, computed by us");
  const why = panel(page).locator(".doubts");
  await expect(why).toHaveCount(1);
  await expect(why).toHaveText(/^Marks called approximate: .+\.$/);
});
