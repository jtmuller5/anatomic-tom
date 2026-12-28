/** The detail panel for the selected muscle. Every value carries its source number. */
import { label, shapesOf, type Atlas, type Attachment, type Action, type Muscle, type Shape, type Sourced } from "./data";
import type { Marks } from "./attachments";
import { h, sourceEntry } from "./dom";
import { Player } from "./player";
import { movementKey, type Movement } from "./pose";
import type { Pose } from "./scene";

export interface PanelEvents {
  select: (id: string | null) => void;
  pose: (pose: Pose | null) => void;
  /** The side of the shape last tapped, if it has one. */
  tapped: () => "left" | "right" | null;
  failed: (id: string) => boolean;
  /** Turn and frame the body for a movement. */
  watch: (pose: Pose) => void;
  waiting: () => number;
  /** Take the selected muscle off the body, or everything that lies over it. */
  hide: () => void;
  uncover: () => void;
}

export class Panel {
  private player: Player | null = null;
  private cited: string[] = [];

  constructor(private root: HTMLElement, private atlas: Atlas, private events: PanelEvents) {}

  private cite(value: Sourced<unknown>): HTMLElement {
    let index = this.cited.indexOf(value.source);
    if (index < 0) index = this.cited.push(value.source) - 1;
    const link = h("a", {
      href: `#source-${index + 1}`,
      attrs: { "aria-label": `Source ${index + 1}` },
      onclick: (event) => {
        event.preventDefault();
        this.root.querySelector(`#source-${index + 1}`)?.scrollIntoView({ block: "nearest" });
      },
    }, `[${index + 1}]`);
    return h("sup", {}, link);
  }

  private field(value: Sourced<unknown> | undefined, text: string, missing: string): Node {
    if (!value) return h("span", { className: "empty" }, missing);
    if (value.value === null) return h("span", { className: "empty" }, missing, this.cite(value));
    return h("span", {}, text, this.cite(value));
  }

  private attachments(kind: "origin" | "insertion", title: string, list: Attachment[]): HTMLElement {
    const items = list.map((a, i) => h("li", {},
      h("p", {}, this.field(a.text, a.text.value, "")),
      h("p", { className: "small" }, "Attaches to: ", this.field(a.bone, label(a.bone.value), ""),
        " · Landmark: ", this.field(a.landmark, a.landmark.value ?? "", "not stated by the source")),
      h("p", { className: "small muted", attrs: { "data-mark": `${kind} ${i}` } }, a.coordinates
        ? h("span", {}, "Marked on the body", this.cite(a.coordinates))
        : "No coordinates, so no marker"),
    ));
    return h("section", { className: "block" },
      h("h3", {}, h("span", { className: `mark ${kind}`, attrs: { "aria-hidden": "true" } }), title),
      items.length ? h("ul", { className: "plain" }, ...items)
        : h("p", { className: "empty" }, `No ${kind} recorded`));
  }

  /** Why there is nothing to play, and the range the source gives all the same. */
  private unplayed(action: Action): HTMLElement {
    const key = movementKey({ joint: action.joint.value, movement: action.movement.value });
    const found = this.atlas.rig.unplayed.find((u) => movementKey(u) === key);
    const reason = action.movement.value === "stabilization" ? "This holds the joint still, so nothing moves."
      : found?.reason ?? "No source we have gives a range for this, so we do not make one up.";
    const range = found?.range;
    return h("div", { className: "why empty" },
      h("p", {}, `${label(action.movement.value)}: no bone movement to show. ${reason}`),
      range && h("p", {}, `Range in the source: ${range.value}${range.unit === "mm" ? " mm" : "°"}`,
        this.cite(range), "."));
  }

  private find(action: Action): Movement | undefined {
    return this.atlas.rig.movements.find(
      (m) => m.joint === action.joint.value && m.movement === action.movement.value);
  }

  /** What the player shows under its slider: the source's range and what ours does with it. */
  private rangeNote(move: Movement): HTMLElement {
    const unit = (u: string) => (u === "mm" ? " mm" : "°");
    const { range, plays } = move;
    // Sources of the fitted motion itself, each listed once.
    const motion = new Map(move.steps.flatMap((s) => [s.turn ?? s.slide!, s.axis, s.pivot, s.curve])
      .filter((v) => v !== undefined).map((v) => [v.source, v]));
    return h("div", { className: "small muted" },
      this.atlas.fixtures && h("p", {}, "Placeholder motion, not a measured range."),
      h("p", {}, range ? `Range in the source: ${range.value}${unit(range.unit)}` : "The source gives no range",
        range && this.cite(range), `. Shown here: ${plays.value}${unit(plays.unit)}`, this.cite(plays), "."),
      move.reverse_of && h("p", {}, `This is ${label(move.reverse_of).toLowerCase()} played backwards.`),
      move.note && h("p", {}, move.note),
      h("p", {}, "Muscles bend with the bones but don't shorten or bulge.", motion.size ? " How the motion was made" : "",
        ...[...motion.values()].map((v) => this.cite(v))));
  }

  private actions(muscle: Muscle, slot: HTMLElement): HTMLElement {
    const buttons: HTMLButtonElement[] = [];
    const items = muscle.actions.map((action) => {
      const move = this.find(action);
      const button = h("button", { type: "button", attrs: { "aria-pressed": "false" } },
        move ? "Show movement" : "Why no movement");
      buttons.push(button);
      button.onclick = () => {
        this.stop();
        for (const other of buttons) other.setAttribute("aria-pressed", String(other === button));
        if (!move) {
          slot.replaceChildren(this.unplayed(action));
          this.renderSources();
        } else {
          // A reversed movement has no steps of its own; its sources are the other's.
          const shown = move.reverse_of
            ? { ...move, steps: this.find({ ...action, movement: { ...action.movement, value: move.reverse_of } })!.steps }
            : move;
          this.player = new Player(move, this.atlas.joints[move.joint] ?? "", action.text?.value ?? "", this.events.tapped(), this.events,
            this.rangeNote(shown));
          slot.replaceChildren(this.player.element);
          this.renderSources();
        }
        slot.scrollIntoView({ block: "nearest" });
      };
      return h("li", { className: "action" },
        h("div", {},
          h("p", {}, this.field(action.movement, label(action.movement.value), ""),
            " ", this.field(action.joint, this.atlas.joints[action.joint.value] ?? "", "")),
          action.text && h("p", { className: "small" }, this.field(action.text, action.text.value, "")),
          h("p", { className: "small muted" }, "Role: ", this.field(action.role,
            action.role.value === "unspecified" ? "not stated by the source" : label(action.role.value).toLowerCase(), ""))),
        button);
    });
    return h("section", { className: "block" }, h("h3", {}, "Actions"),
      items.length ? h("ul", { className: "plain" }, ...items)
        : h("p", { className: "empty" }, "No action recorded"),
      slot);
  }

  private facts(muscle: Muscle): HTMLElement {
    const byId = (id: string) => this.atlas.muscles.find((m) => m.id === id)!;
    const link = (m: Muscle) =>
      h("button", { type: "button", onclick: () => this.events.select(m.id) }, m.name.value);
    const parts = this.atlas.muscles.filter((m) => m.parent?.value === muscle.id);
    const rows: [string, Node][] = [
      ["Region", this.field(muscle.region, label(muscle.region.value), "")],
      ["Sides", this.field(muscle.paired, muscle.paired.value ? "Left and right" : "Single", "")],
      ["Nerve", this.field(muscle.nerve, muscle.nerve?.value ?? "", "Not recorded")],
      ["Training areas", this.field(muscle.training_areas, muscle.training_areas.value.map(label).join(", ") || "No matching muscle", "")],
    ];
    if (muscle.parent) {
      rows.push(["Part of", h("span", {}, link(byId(muscle.parent.value)), this.cite(muscle.parent))]);
    }
    if (parts.length) {
      rows.push(["Parts", h("span", { className: "row" },
        ...parts.map((p) => h("span", {}, link(p), this.cite(p.parent!))))]);
    }
    return h("section", { className: "block" },
      h("dl", {}, ...rows.flatMap(([term, value]) => [h("dt", {}, term), h("dd", {}, value)])));
  }

  private shapeNote(muscle: Muscle): HTMLElement {
    const { files, fromParent } = shapesOf(this.atlas.muscles, muscle.id);
    if ([...files].some((f) => this.events.failed(f))) {
      return h("p", { className: "empty" }, "The 3D shape for this muscle failed to load");
    }
    if (!files.size) return h("p", { className: "empty" }, "No 3D shape for this muscle yet");
    if (fromParent) {
      return h("p", { className: "empty" },
        `No 3D shape of its own. All of ${fromParent.name.value} is highlighted.`);
    }
    if (!muscle.shapes.length) {
      return h("p", { className: "empty" }, "No 3D shape of its own. Its parts are highlighted.");
    }
    const source = muscle.mesh ?? { value: muscle.shapes, source: "shape_links" };
    return h("p", { className: "small muted" },
      muscle.covers_more ? `The highlighted shape is ${muscle.covers_more}.` : "3D shape",
      this.cite(source));
  }

  private renderSources(): void {
    const list = this.root.querySelector("#sources");
    list?.replaceChildren(...this.cited.map((id, i) =>
      h("li", { id: `source-${i + 1}` }, `[${i + 1}] `, ...sourceEntry(this.atlas.sources[id]!))));
  }

  /** Say for each origin and insertion whether it is marked on the body, once that is known. */
  showMarks(marks: Marks): void {
    const source = this.atlas.attachments?.source;
    if (!source) return;
    for (const line of this.root.querySelectorAll<HTMLElement>("[data-mark]")) {
      const [role, entry] = line.dataset.mark!.split(" ");
      const patches = marks.patches.filter((p) => p.role === role && p.entries.includes(Number(entry)));
      const why = marks.none.find((n) => n.role === role && n.entry === Number(entry))?.reason;
      let text: string | null = null;
      if (marks.fromParts) text = "Marked on the body from its parts, computed by us";
      else if (patches.length) {
        text = patches.some((p) => p.confidence === "low")
          ? "Marked on the body, approximate, computed by us" : "Marked on the body, computed by us";
      } else if (why) {
        // A reason that is a whole sentence stands alone; a fragment needs the lead-in.
        text = /^[A-Z]/.test(why) ? why : `Not marked: ${why}`;
      }
      if (text) line.replaceChildren(text, this.cite({ value: text, source }));
    }
    if (!marks.fromParts) this.explainApproximate(marks);
    this.renderSources();
  }

  /** Say once why some of this muscle's lines say "approximate". */
  private explainApproximate(marks: Marks): void {
    const why = [...new Set(marks.patches.flatMap((p) => p.doubts ?? []))];
    const first = this.root.querySelector("[data-mark]")?.closest("section");
    if (why.length) {
      first?.before(h("p", { className: "small muted doubts" }, `Marks called approximate: ${why.join("; ")}.`));
    }
  }

  /** Say that the marks exist but didn't arrive, which is not the same as having none. */
  marksFailed(): void {
    for (const line of this.root.querySelectorAll<HTMLElement>("[data-mark]")) {
      line.replaceChildren("The marks failed to load. Check the connection, then close this muscle and pick it again.");
    }
  }

  private peel(): HTMLElement {
    return h("div", { className: "row peel" },
      h("button", { type: "button", onclick: () => this.events.uncover() }, "Uncover"),
      h("button", { type: "button", onclick: () => this.events.hide() }, "Hide it"));
  }

  /** A shape nobody has written yet, or one that is several records. No anatomy text. */
  showShape(shape: Shape): void {
    this.stop();
    this.cited = [];
    this.root.hidden = false;
    const cite = () => this.cite({ value: shape.file, source: shape.release ?? "fixture_source" });
    const records = this.atlas.muscles.filter((m) => m.shapes.includes(shape.file));
    const side = shape.side === "mid" ? "Middle" : label(shape.side);
    this.root.replaceChildren(
      h("div", { className: "panel-head" },
        h("div", {}, h("h2", {}, shape.name, cite())),
        h("button", { type: "button", onclick: () => this.events.select(null) }, "Close")),
      this.peel(),
      records.length
        ? h("section", { className: "block" }, h("p", {}, "This shape is part of:"),
            h("div", { className: "row" }, ...records.map((m) => h("button",
              { type: "button", onclick: () => this.events.select(m.id) }, m.name.value))))
        : h("p", { className: "empty" }, "No muscle record yet, so no origin, insertion or action"),
      h("section", { className: "block" }, h("dl", {},
        h("dt", {}, "Source name"), h("dd", {}, shape.name, cite()),
        ...(shape.fma ? [h("dt", {}, "FMA id"), h("dd", {}, shape.fma, cite())] : []),
        h("dt", {}, "Side"), h("dd", {}, side, shape.side_from === "name"
          ? cite() : h("span", { className: "muted small" }, " (from where the shape sits)")))),
      h("section", { className: "block small" }, h("h3", {}, "Sources"),
        h("ol", { className: "plain", id: "sources" })));
    this.renderSources();
    this.root.scrollTop = 0;
  }

  private stop(): void {
    this.player?.close();
    this.player = null;
    this.events.pose(null);
  }

  show(muscle: Muscle | null): void {
    this.stop();
    this.cited = [];
    this.root.hidden = !muscle;
    if (!muscle) return this.root.replaceChildren();
    const slot = h("div", { className: "block" });
    const latin = muscle.latin_name;
    this.root.replaceChildren(...[
      h("div", { className: "panel-head" },
        h("div", {},
          h("h2", { title: muscle.name.value }, h("span", {}, muscle.name.value), this.cite(muscle.name))),
        h("button", { type: "button", onclick: () => this.events.select(null) }, "Close")),
      !!shapesOf(this.atlas.muscles, muscle.id).files.size && this.peel(),
      h("p", { className: "latin" }, this.field(latin, latin.value ?? "", "No Latin name recorded")),
      this.atlas.fixtures && h("p", { className: "small" }, "Fixture: made up for testing"),
      this.shapeNote(muscle),
      this.facts(muscle),
      this.attachments("origin", "Origin", muscle.origins),
      this.attachments("insertion", "Insertion", muscle.insertions),
      this.actions(muscle, slot),
      h("section", { className: "block small" }, h("h3", {}, "Sources"),
        h("ol", { className: "plain", id: "sources" })),
    ].filter((node) => node !== false));
    this.renderSources();
    this.root.scrollTop = 0;
  }
}
