/** Play, pause, speed, side and frame slider for one movement. */
import { label } from "./data";
import { h } from "./dom";
import type { Movement, PlayedSide } from "./pose";
import type { Pose } from "./scene";

export interface PlayerEvents {
  pose: (pose: Pose) => void;
  watch: (pose: Pose) => void;
  waiting: () => number;
}

export const FRAMES = 60;
const FRAMES_PER_SECOND = 30;
const SPEEDS = [0.25, 0.5, 1, 2];
const SIDE_NAMES: Record<PlayedSide, string> = { left: "Left side", right: "Right side", both: "Both sides" };

export class Player {
  readonly element: HTMLElement;
  private frame = 0;
  private direction = 1;
  private speed = 1;
  private request = 0;
  private last = 0;
  private play: HTMLButtonElement;
  private slider: HTMLInputElement;
  private readout = h("p", { className: "small muted" });
  private side: PlayedSide;
  private waited = 0;
  private status = h("p", { className: "small", attrs: { role: "status" } });

  /** condition is the record's note on the action, such as "Both sides." or "One side". */
  constructor(private move: Movement, joint: string, condition: string, tapped: "left" | "right" | null,
    private events: PlayerEvents, note: Node) {
    // A spine or jaw movement follows one side's muscle; a limb can play on both.
    let sides: PlayedSide[] = move.sides === "bone" ? ["left", "right", "both"] : ["left", "right"];
    // An action that needs both sides working lights both; one side's action never does.
    if (condition.startsWith("Both sides")) sides = ["both"];
    else if (condition.startsWith("One side")) sides = ["left", "right"];
    this.side = sides.length === 1 ? sides[0]!
      : tapped ?? (sides.includes("both") ? "both" : "left");
    this.play = h("button", { type: "button", onclick: () => this.toggle() }, "Play");
    this.slider = h("input", {
      type: "range", min: "0", max: String(FRAMES), step: "1", value: "0",
      attrs: { "aria-label": "Frame" },
      oninput: () => {
        this.stop();
        this.frame = Number(this.slider.value);
        this.show();
      },
    });
    const side = h("select", {
      attrs: { "aria-label": "Side" },
      onchange: () => {
        this.side = side.value as PlayedSide;
        this.show();
        this.begin();
      },
    }, ...sides.map((s) => h("option", { value: s, selected: s === this.side }, SIDE_NAMES[s])));
    const speed = h("select", {
      attrs: { "aria-label": "Speed" },
      onchange: () => (this.speed = Number(speed.value)),
    }, ...SPEEDS.map((s) => h("option", { value: String(s), selected: s === 1 }, `${s}×`)));
    this.element = h("div", { className: "player" },
      h("p", {}, `${label(move.movement)} ${joint}`),
      h("div", { className: "row" }, this.play, side, speed),
      this.status, this.slider, this.readout, note);
    this.show();
    this.begin();
  }

  /** Frame the movement, and hold Play until every muscle in it can follow the bones. */
  private begin(): void {
    this.events.watch({ move: this.move, amount: this.frame / FRAMES, side: this.side });
    cancelAnimationFrame(this.waited);
    let most = 0;
    const check = () => {
      const left = this.events.waiting();
      const waiting = left > 0;
      most = Math.max(most, left);
      if (waiting) this.stop();
      this.play.disabled = this.slider.disabled = waiting;
      // A count that moves: on a slow phone this takes a while.
      const text = !waiting ? "" : most > 1 ? `Getting the muscles ready: ${most - left} of ${most}…`
        : "Getting the muscles ready…";
      if (this.status.textContent !== text) this.status.textContent = text;
      if (waiting) this.waited = requestAnimationFrame(check);
    };
    check();
  }

  private toggle(): void {
    if (this.request) return this.stop();
    this.play.textContent = "Pause";
    this.last = performance.now();
    const step = (now: number) => {
      const moved = (Math.max(0, now - this.last) / 1000) * FRAMES_PER_SECOND * this.speed;
      this.last = now;
      this.frame += moved * this.direction;
      if (this.frame >= FRAMES || this.frame <= 0) {
        this.direction = this.frame >= FRAMES ? -1 : 1;
        this.frame = Math.min(FRAMES, Math.max(0, this.frame));
      }
      this.show();
      this.request = requestAnimationFrame(step);
    };
    this.request = requestAnimationFrame(step);
  }

  /** Also gives up waiting: the player is going away. */
  close(): void {
    this.stop();
    cancelAnimationFrame(this.waited);
  }

  stop(): void {
    cancelAnimationFrame(this.request);
    this.request = 0;
    this.play.textContent = "Play";
  }

  private show(): void {
    const frame = Math.round(this.frame);
    this.slider.value = String(frame);
    // A reversed movement starts where the other ends.
    const share = this.move.reverse_of ? 1 - frame / FRAMES : frame / FRAMES;
    const { value, unit } = this.move.plays;
    const amount = unit === "mm" ? `${(value * share).toFixed(1)} mm` : `${Math.round(value * share)}°`;
    this.readout.textContent = `Frame ${frame} of ${FRAMES}, ${amount}`;
    this.events.pose({ move: this.move, amount: this.frame / FRAMES, side: this.side });
  }
}
