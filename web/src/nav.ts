/**
 * The address says what is open: #m=<muscle or shape> and, above it, the search
 * sheet. So Back closes what was opened, a reload keeps it and a muscle can be
 * linked. Everything else draws from what this reports.
 */
export interface Place {
  /** A muscle record or a shape file. */
  selected: string | null;
  sheet: boolean;
}

export class Nav {
  /** A pick that waits for Back to take the sheet's entry away. */
  private pending: string | null | undefined;

  constructor(private show: (place: Place) => void, private known: (id: string) => boolean) {
    addEventListener("popstate", () => {
      if (this.pending !== undefined) {
        history.replaceState(history.state, "", this.url(this.pending));
        this.pending = undefined;
      }
      this.show(this.read());
    });
    // A link typed or followed while the app is open.
    addEventListener("hashchange", () => this.show(this.read()));
  }

  /** What the address names. A name we don't have is taken out of it, leaving the body. */
  private read(): Place {
    let selected = new URLSearchParams(location.hash.slice(1)).get("m");
    if (selected !== null && !this.known(selected)) {
      history.replaceState(history.state, "", this.url(null));
      selected = null;
    }
    return { selected, sheet: !!(history.state as { sheet?: boolean } | null)?.sheet };
  }

  start(): void {
    // A reload closes the sheet: it keeps only what was picked.
    history.replaceState({ ...(history.state as object | null), sheet: false }, "");
    this.show(this.read());
  }

  private url(selected: string | null): string {
    return `${location.pathname}${location.search}${selected ? `#m=${encodeURIComponent(selected)}` : ""}`;
  }

  /** Pick a muscle, or nothing. Back from a picked muscle returns to the body. */
  select(selected: string | null): void {
    const state = (history.state ?? {}) as { opened?: boolean; sheet?: boolean };
    const before = this.read().selected;
    if (state.sheet && before) {
      // Picked in the sheet over another muscle: that muscle's entry becomes this one's.
      this.pending = selected;
      return history.back();
    } else if (state.sheet) {
      // Picked in the sheet over the bare body: its entry becomes the muscle's.
      history.replaceState({ opened: true }, "", this.url(selected));
    } else if (!selected) {
      // Take back the entry that opening made, if there is one; a link has none.
      if (state.opened) return history.back();
      history.replaceState({}, "", this.url(null));
    } else if (before) history.replaceState(state, "", this.url(selected));
    else history.pushState({ opened: true }, "", this.url(selected));
    this.show(this.read());
  }

  openSheet(): void {
    history.pushState({ sheet: true }, "");
    this.show(this.read());
  }

  /** The sheet was closed by its own button, Escape or a tap outside. */
  sheetClosed(): void {
    if (this.read().sheet && this.pending === undefined) history.back();
  }
}
