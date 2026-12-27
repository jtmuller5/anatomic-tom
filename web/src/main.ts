import "./style.css";
import { loadMarks } from "./attachments";
import { loadAtlas, shapesOf } from "./data";
import { Nav, type Place } from "./nav";
import { Panel } from "./panel";
import { BodyScene } from "./scene";
import { activeCount, defaults, FindSheet, type Theme } from "./sheet";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const dark = window.matchMedia("(prefers-color-scheme: dark)");

function storedTheme(): Theme {
  try {
    const value = localStorage.getItem("theme");
    return value === "light" || value === "dark" ? value : "system";
  } catch {
    return "system";
  }
}

async function main(): Promise<void> {
  const settings = defaults(storedTheme());
  const applyTheme = () => {
    const theme = settings.theme === "system" ? (dark.matches ? "dark" : "light") : settings.theme;
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("theme", settings.theme);
    } catch {
      // Private browsing: the choice just isn't remembered.
    }
  };
  dark.addEventListener("change", applyTheme);
  applyTheme();

  const message = $("stage-message");
  const say = (text: string) => {
    message.textContent = text;
    message.hidden = !text;
  };
  const atlas = await loadAtlas().catch((error: unknown) => {
    say("No atlas data. Run npm run data, then reload.");
    $("subtitle").textContent = "No data";
    throw error;
  });
  $("subtitle").textContent = atlas.fixtures
    ? "Fixtures only, not real anatomy"
    : atlas.muscles.length === atlas.listed ? `${atlas.listed} muscles and parts`
    : `${atlas.muscles.length} of ${atlas.listed} muscles written`;

  let scene: BodyScene | null = null;
  let selected: string | null = null;
  let tapped: "left" | "right" | null = null;
  /** The side under the finger, for the selection the tap is about to make. */
  let tapping: "left" | "right" | null = null;
  const shapes = (id: string) => atlas.muscles.some((m) => m.id === id)
    ? shapesOf(atlas.muscles, id).files : new Set([id]);
  const update = () => {
    applyTheme();
    scene?.apply({
      ...settings,
      selectedId: selected,
      selected: selected ? shapes(selected) : new Set(),
      fadeOthers: settings.fadeOthers,
    });
    const count = activeCount(settings);
    $("badge").textContent = String(count);
    $("badge").hidden = !count;
    $("show-all").hidden = !scene?.hiddenCount;
  };
  /** Fetch the muscle's patches and show them, unless another has been picked meanwhile. */
  const mark = async (id: string) => {
    const marks = await loadMarks(atlas, id).catch((error: unknown) => {
      console.warn(`no attachment marks for ${id}`, error);
      return "failed" as const;
    });
    if (selected !== id || !marks) return;
    if (marks === "failed") return panel.marksFailed();
    panel.showMarks(marks);
    scene?.setPatches(id, marks.patches);
  };
  /** Draw the selection the address names. */
  const show = (id: string | null) => {
    tapped = tapping;
    tapping = null;
    selected = id;
    const muscle = atlas.muscles.find((m) => m.id === id);
    const shape = atlas.shapes.find((s) => s.file === id);
    if (shape && !muscle) panel.showShape(shape);
    else panel.show(muscle ?? null);
    update();
    if (selected) scene?.focus(shapes(selected), tapped);
    if (muscle) void mark(muscle.id);
  };
  const dialog = $<HTMLDialogElement>("find");
  const nav = new Nav((place: Place) => {
    if (place.sheet && !dialog.open) sheet.open();
    if (!place.sheet && dialog.open) dialog.close();
    if (place.selected !== selected) show(place.selected);
  }, (id) => atlas.muscles.some((m) => m.id === id) || atlas.shapes.some((s) => s.file === id));
  const panel = new Panel($("panel"), atlas, {
    select: (id) => nav.select(id),
    pose: (pose) => scene?.setPose(pose),
    watch: (pose) => scene?.watch(pose),
    waiting: () => scene?.waiting() ?? 0,
    tapped: () => tapped,
    failed: (id) => scene?.failed.has(id) ?? false,
    hide: () => {
      // With the muscle gone there is nothing selected, so a tap reaches what lay under it.
      scene?.hide(shapes(selected!));
      nav.select(null);
      update();
    },
    uncover: () => {
      scene?.uncover(shapes(selected!));
      update();
    },
  });
  const sheet = new FindSheet(dialog, atlas, settings, update, (id) => nav.select(id));
  dialog.addEventListener("close", () => nav.sheetClosed());
  $("open-find").onclick = () => nav.openSheet();
  $("show-all").onclick = () => {
    scene?.showAll();
    update();
  };
  for (const button of document.querySelectorAll<HTMLButtonElement>("#views [data-turn]")) {
    button.onclick = () => scene?.turn(Number(button.dataset.turn));
  }
  $("whole-body").onclick = () => scene?.resetView();

  try {
    scene = new BodyScene($("stage"), atlas);
  } catch (error) {
    // Search and details still work without 3D.
    console.warn(error);
    say("This browser can't show 3D. Use Find and filter to read about a muscle.");
    nav.start();
    return;
  }
  // A tapped shape opens the most exact muscle it is: the one with the fewest shapes.
  // With no record, or several equally exact, the panel says so and lists them.
  scene.onPick = (file) => {
    if (!file) return nav.select(null);
    const records = atlas.muscles.filter((m) => m.shapes.includes(file));
    const least = Math.min(...records.map((m) => m.shapes.length));
    const exact = records.filter((m) => m.shapes.length === least);
    const side = atlas.shapes.find((s) => s.file === file)?.side;
    tapping = side === "left" || side === "right" ? side : null;
    nav.select(exact.length === 1 ? exact[0]!.id : file);
  };
  update();
  say("Loading bones");
  // A linked muscle reads at once; its shapes are framed when they arrive.
  nav.start();
  await scene.load(say);
  if (selected) scene.focus(shapes(selected), tapped);
  say(scene.failed.size ? "Some 3D shapes failed to load"
    : atlas.muscles.length || atlas.shapes.length ? "" : "The atlas has no muscles yet");
  Object.assign(window, { atlasDebug: scene.debug() });
}

void main();
