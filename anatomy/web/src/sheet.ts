/** One bottom sheet for search, region filter, layers and appearance. */
import { fold, label, search, type Atlas } from "./data";
import { creditEntries, h } from "./dom";
import type { Visibility } from "./scene";

export type Theme = "system" | "light" | "dark";
export interface Settings {
  muscles: Visibility;
  bones: Visibility;
  markers: boolean;
  fadeOthers: boolean;
  regions: Set<string>;
  theme: Theme;
}

export const defaults = (theme: Theme): Settings => ({
  muscles: "show", bones: "show", markers: true, fadeOthers: true, regions: new Set(), theme,
});

/** How many filters and layers differ from the start. Appearance doesn't count. */
export function activeCount(s: Settings): number {
  return s.regions.size + [s.muscles !== "show", s.bones !== "show", !s.markers, !s.fadeOthers]
    .filter(Boolean).length;
}

export class FindSheet {
  private query = "";
  private results = h("ul", { className: "plain" });
  private status = h("p", { className: "small muted", attrs: { role: "status" } });

  constructor(
    private dialog: HTMLDialogElement,
    private atlas: Atlas,
    private settings: Settings,
    private changed: () => void,
    private select: (id: string) => void,
  ) {
    dialog.addEventListener("click", (e) => e.target === dialog && dialog.close());
    this.draw();
  }

  open(): void {
    this.dialog.showModal();
  }

  private choice<T extends string>(name: string, options: [T, string][], current: T, set: (v: T) => void) {
    const buttons = options.map(([value, text]) => h("button", {
      type: "button",
      attrs: { "aria-pressed": String(value === current) },
      onclick: () => {
        set(value);
        for (const b of buttons) b.setAttribute("aria-pressed", String(b.textContent === text));
        this.changed();
      },
    }, text));
    return h("fieldset", {}, h("legend", {}, name), h("div", { className: "row" }, ...buttons));
  }

  private toggle(text: string, key: "markers" | "fadeOthers"): HTMLElement {
    const button = h("button", {
      type: "button",
      attrs: { "aria-pressed": String(this.settings[key]) },
      onclick: () => {
        this.settings[key] = !this.settings[key];
        button.setAttribute("aria-pressed", String(this.settings[key]));
        this.changed();
      },
    }, text);
    return button;
  }

  private draw(): void {
    const s = this.settings;
    const layers: [Visibility, string][] = [["show", "Show"], ["fade", "Fade"], ["hide", "Hide"]];
    const regions = this.atlas.regions.map((region) => {
      const button = h("button", {
        type: "button",
        attrs: { "aria-pressed": String(s.regions.has(region)) },
        onclick: () => {
          if (!s.regions.delete(region)) s.regions.add(region);
          button.setAttribute("aria-pressed", String(s.regions.has(region)));
          this.list();
          this.changed();
        },
      }, label(region));
      return button;
    });
    this.dialog.replaceChildren(h("div", { className: "sheet" }, ...[
      h("div", { className: "panel-head" },
        h("div", {}, h("h2", { id: "find-title" }, "Find and filter")),
        h("button", { type: "button", onclick: () => this.dialog.close() }, "Done")),
      h("input", {
        type: "search", placeholder: "Muscle or gym name", value: this.query,
        attrs: { "aria-label": "Search muscles by name, such as quads or rectus femoris" },
        oninput: (e) => {
          this.query = (e.target as HTMLInputElement).value;
          this.list();
        },
      }),
      h("details", {}, h("summary", {}, "Regions"), h("div", { className: "row" }, ...regions)),
      h("details", {}, h("summary", {}, "Layers and appearance"), h("div", {},
        this.choice("Muscles", layers, s.muscles, (v) => (s.muscles = v)),
        this.choice("Bones", layers, s.bones, (v) => (s.bones = v)),
        h("div", { className: "row" },
          this.toggle("Attachment markers", "markers"),
          this.toggle("Fade others on select", "fadeOthers")),
        this.choice<Theme>("Theme", [["system", "System"], ["light", "Light"], ["dark", "Dark"]],
          s.theme, (v) => (s.theme = v)),
        h("button", {
          type: "button",
          onclick: () => {
            Object.assign(s, defaults(s.theme));
            this.draw();
            this.changed();
          },
        }, "Reset filters and layers"))),
      // Always in sight; the long list is below the results.
      this.credit(),
      this.status,
      this.results,
      this.sources(),
    ]));
    this.list();
  }

  private credit(): HTMLElement {
    const lines = new Set(Object.values(this.atlas.sources)
      .map((source) => source.attribution ?? "").filter((a) => a.startsWith("BodyParts3D")));
    const [first] = lines;
    return h("p", { className: "small muted credit" },
      first ? `3D shapes: ${first}. ` : "", h("button", {
        type: "button",
        onclick: () => {
          const all = this.dialog.querySelector<HTMLDetailsElement>("#credits")!;
          all.open = true;
          all.scrollIntoView();
        },
      }, "All sources"));
  }

  /** One entry for each work: most records cite another page of the same few. */
  private sources(): HTMLElement {
    const list = h("ul", { className: "plain small" });
    const details = h("details", {
      id: "credits",
      ontoggle: () => {
        if (!details.open || list.childElementCount) return;
        list.append(...creditEntries(Object.values(this.atlas.sources)));
      },
    }, h("summary", {}, "Sources and credits"), list);
    return details;
  }

  private result(id: string, ...lines: (Node | false)[]): HTMLElement {
    return h("li", {}, h("button", {
      type: "button",
      className: "result",
      attrs: { "data-id": id },
      onclick: () => {
        this.dialog.close();
        this.select(id);
      },
    }, ...lines));
  }

  private list(): void {
    const words = fold(this.query).split(/\s+/);
    // Shapes nobody has written yet have no region, so a region filter leaves them out.
    const unwritten = this.settings.regions.size ? [] : this.atlas.shapes.filter(
      (s) => !s.records.length && words.every((w) => fold(s.name).includes(w)));
    const found = search(this.atlas, this.query);
    const shown = found.muscles.filter((m) =>
      !this.settings.regions.size || this.settings.regions.has(m.region.value));
    this.status.textContent = shown.length || unwritten.length
      ? `${shown.length} of ${this.atlas.muscles.length} muscles` +
        (unwritten.length ? `, ${unwritten.length} shapes not written yet` : "")
      : found.note ?? "No muscle matches";
    this.results.replaceChildren(...shown.map((m) => this.result(m.id,
      h("span", {}, m.name.value),
      h("span", { className: "latin small" }, m.latin_name.value ?? "No Latin name recorded"),
      !m.shapes.length && h("span", { className: "muted small" }, "No 3D shape"))),
    ...unwritten.map((s) => this.result(s.file,
      h("span", {}, s.name), h("span", { className: "muted small" }, "Shape only, not written yet"))));
  }
}
