# Changelog

The atlas has one version number, in `VERSION`, as `MAJOR.MINOR.PATCH`. Raise:

- **MAJOR** when something a user of the data relies on breaks: an id removed or renamed, a change of file
  format, frame or unit, or a skeleton change that makes an old pose mean something else.
- **MINOR** when content is added or a value changes: new records, muscles, joints or fields, corrected
  attachments, ranges or axes.
- **PATCH** when no data value changes: typos, credits, documents.

Before 1.0.0, a MINOR release may also break. After a change: add a line here, set `VERSION`, run
`uv run python -m atlas manifest`. In the manifest, a part's `version` is the release in which its file last
changed.

## 0.2.0

First public version of anatomic-tom: 339 muscle records, bone and muscle shapes, computed attachment areas, the
movement rig, the skeleton with its atlas man character, three example movements, vocabularies, schema, viewer
and tools.
