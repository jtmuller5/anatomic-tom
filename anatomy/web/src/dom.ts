/** Build elements without innerHTML, so data text is never parsed as markup. */
import type { Source } from "./data";

type Child = Node | string | null | false | undefined;

export function h<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  props: Partial<HTMLElementTagNameMap[K]> & { attrs?: Record<string, string> } = {},
  ...children: Child[]
): HTMLElementTagNameMap[K] {
  const element = document.createElement(tag);
  const { attrs, ...rest } = props;
  Object.assign(element, rest);
  for (const [name, value] of Object.entries(attrs ?? {})) element.setAttribute(name, value);
  element.append(...children.filter((c): c is Node | string => !!c || c === ""));
  return element;
}

/** A source's title (linked when it has a web address), licence and note. */
const external = (url: string | undefined, text: string) =>
  url && /^https?:\/\//.test(url) ? h("a", { href: url, target: "_blank", rel: "noreferrer" }, text) : text;

export function sourceEntry(source: Source): (Node | string)[] {
  const link = external;
  return [
    link(source.url, source.title),
    ...(source.attribution ? [h("div", {}, source.attribution)] : []),
    h("div", { className: "muted" }, "Licence: ", link(source.licence_url, source.licence)),
    ...(source.note ? [h("div", { className: "muted" }, source.note)] : []),
  ];
}

/** The work a source is a page of: "Gray, Anatomy of the Human Body", or just "Wikipedia". */
const work = (source: Source) => source.title.startsWith("Wikipedia, ") ? "Wikipedia"
  : source.title.split(", ").slice(0, 2).join(", ");

/**
 * One entry for each work, however many of its pages are cited: its licences,
 * its credit lines and a link to every page.
 */
export function creditEntries(sources: Source[]): HTMLElement[] {
  const works = new Map<string, Source[]>();
  for (const source of sources) works.set(work(source), [...(works.get(work(source)) ?? []), source]);
  return [...works].map(([name, pages]) => {
    if (pages.length === 1) return h("li", {}, ...sourceEntry(pages[0]!));
    const distinct = (key: (s: Source) => string | undefined) =>
      [...new Map(pages.filter((p) => key(p)).map((p) => [key(p)!, p])).values()];
    const linked = distinct((p) => p.url);
    return h("li", {},
      `${name} (${pages.length} passages)`,
      ...distinct((p) => p.attribution).map((p) => h("div", {}, p.attribution!)),
      ...distinct((p) => p.licence).map((p) => h("div", { className: "muted" }, "Licence: ",
        external(p.licence_url, p.licence))),
      linked.length > 0 && h("div", { className: "pages" }, ...linked.map((p, i) => external(p.url,
        linked.length === 1 ? "Open it" : p.title.slice(name.length + 2).split(" (revision")[0] || `Page ${i + 1}`))));
  });
}
