# Writing muscle records for a region

A record says where one muscle, head or part attaches, what it does and which nerve serves it. You write it from saved source passages. `data/records/arm/` is the fullest example, and `data/records/neck/` and `data/records/forearm/` show an old name, rotation and finger joints.

## One name per landmark

A record keeps its source's words for a landmark. When two records name one place differently, add the pair to `vocab/landmarks.json` (bone, the name used, the name to show): the atlas shows one. A test fails when two names on a bone differ only in the bone's own name or a plural. Run `uv run python tools/consistency.py` after writing records and read what it lists.

## Setting up

The saved source passages are other people's text, so they aren't in this repository. To check new records against them,
collect your own copies (`tools/fetch_ref.py` fetches the university pages) and point at them:

```bash
uv sync
export ATLAS_SOURCES=/path/to/your/saved/sources
```

Without them `tools/make_records.py` still builds, and says that it did not check references, landmarks or wording.

## Files

| You write | A tool generates |
|---|---|
| `data/records/<region>/<id>.toml` | `data/atlas/muscles/<region>/<id>.json` |
| `data/crosscheck/<region>.toml` | `data/crosscheck/<region>.md` |

Don't edit the generated files.

## Steps for one muscle

1. Find the muscle's university pages (below) and save them:

   ```bash
   uv run python tools/fetch_ref.py uw:extensor-digiti-minimi loyola:edm
   ```

2. Print every saved passage, with the reference you copy into the record:

   ```bash
   uv run python tools/extract.py <id> --also "<old name>"
   ```

   Don't save the output anywhere git can see. Once the record exists, `extract.py` uses its `search` and `refs`.

3. Read all of it. Gray's "Nerves" and "Actions" paragraphs sit after the last muscle of a group, and `extract.py` prints them even when they don't name your muscle, so check which muscles each sentence means. Some muscles get no such paragraph (`tools/gray_coverage.py` lists them): take those facts from the next source.
4. Write `data/records/<region>/<id>.toml`.
5. Generate, check, compare and test:

   ```bash
   uv run python tools/make_records.py <region>
   uv run python tools/crosscheck.py <region>
   uv run python -m atlas validate data/atlas data/canonical/muscles.csv --region <region>   # once complete
   uv run pytest -q
   uv run python tools/stats.py <region>
   ```

6. Fix what the tools report. Give every disagreement a reason in `data/crosscheck/<region>.toml`, run step 5 again and commit your files.

## The record

```toml
search = ["Extensor digiti quinti proprius"]   # old names and OCR spellings, for extract.py
also_called = []                   # names OpenStax or a passage uses for this muscle only
refs = ["uw:extensor-digiti-minimi", "loyola:edm"]   # university pages; a head uses its muscle's
part_label = "anterior"            # only when a page calls a part something else than the list does
training_areas = ["forearms"]               # [] when nothing fits
training_areas_why = "..."                  # only when you match by training action

[nerve]                            # leave the table out if no source gives one
text = "Posterior interosseous nerve (C7, C8)"
src = "uw:extensor-digiti-minimi#nerve"
# also_src = "..."                 # a second passage, when the text rests on two

[[origin]]                         # one per bone or landmark; [[insertion]] is the same
bone = "humerus"                   # from vocab/bones.json or vocab/extra/
landmark = "lateral epicondyle"    # "" when no source names one
text = "By a thin slip from the common extensor tendon."
src = "gray:454:34041"
bone_src = "uw:extensor-digiti-minimi#origin"       # when src doesn't name the bone
landmark_src = "uw:extensor-digiti-minimi#origin"   # when src doesn't use the landmark's words

[[action]]
joint = "wrist"
movement = "extension"
role = "synergist"                 # leave out when unspecified
src = "gray:456:34215"
# text = "Acting from above."       # only when it depends on a side or the fixed end
# role_src = "..."                 # when the role comes from another passage

[[except]]                         # heads and parts only, see below
joint = "glenohumeral"
movement = "extension"
reason = "This head arises from the humerus only."

[[second]]                         # OpenStax only, see "Cross-check"
src = "openstax:m46495:fs-id1908413"
origin = ["humerus"]
action = ["extension"]
```

Name, Latin name, region, parent and left or right come from the canonical list. Shapes and coordinates aren't part of this job.

## Which source

Fill a field from the first source that has it:

1. Gray's 1918.
2. OpenStax, the CC BY 4.0 commit that `extract.py` reads. Never the current book.
3. A university or government anatomy page.
4. Wikipedia, only when none of the others gives that fact. Take the bare fact.

For actions, add any movement that a source from 1 to 3 states without a condition, even if Gray's lists others.

When two sources disagree on a main fact (a bone, a movement, a nerve or its levels), a modern one (3, or OpenStax) beats Gray's, and the record cites the modern one. Wikipedia alone never overrides another source: look for a university page, and if none settles it, Gray's stands. A source that says less isn't disagreeing. Put every conflict in the cross-check file.

**Opposite directions** (medial against lateral rotation, inversion against eversion, and so on) are counted instead. This rule beats the paragraph above.

- Each university page, Gray's and OpenStax count one each. All of OpenStax's passages together are one source.
- A source that allows both directions counts for neither. A silent source counts for neither.
- Follow the side with more sources. Wikipedia only breaks a tie. A Wikipedia claim marked "citation needed" breaks none.
- With a tie that Wikipedia doesn't break, leave the movement out and write "sources conflict" in the cross-check file.
- Check the frame of reference first. Turning the shin inward with the thigh still is the same movement as turning the thigh outward with the foot planted, so those two sources agree.

A peer-reviewed study (muscle activity or biomechanics) counts as a modern source for one fact, where no page or book settles it. Save its Europe PMC XML, list it in `atlas/modern.py` and cite it as `study:PMC…#abstract`, or `#text` when only the body of the article says it.

No anatomy from memory, not even a landmark you're sure of.

### University pages

| Site | Reference | Covers | Use first? |
|---|---|---|---|
| University of Washington muscle atlas | `uw:<slug>`, slug as in `https://rad.uw.edu/muscle-atlas/<slug>` | Upper and lower limb, with the muscles that move the shoulder girdle from the trunk. No head, neck or deep back, and not every small muscle (no lumbricals page) | Yes |
| Loyola LUMEN master muscle list | `loyola:<code>`, code from the list | Every region | Second |

The menu on any saved Washington page lists its muscles. For Loyola's codes, run `tools/fetch_ref.py loyola:alpha` and read the links. Loyola pages aren't fully independent of Wikipedia. Another site can be added to `atlas/modern.py`.

## Nerves

Use Washington's nerve and levels, else Loyola's, else Gray's. When Loyola has everything Washington has plus a branch, use Loyola's. Take the levels from one page and don't merge lists. This replaces Gray's only for the same nerve. When Gray's names another nerve or branch that the modern page doesn't mention, keep it in the text and cite both (`also_src`), as the sternocleidomastoid record does. Note what the others say under `[notes]`.

A head or part gets no nerve of its own unless a source names it. The generator writes `nerve_of`, which points the viewer at the muscle's nerve.

## Landmarks and wording

- A bone must be named, by itself or by one of its parts, in the passage cited for it (`bone_src`). "Lateral epicondyle" alone doesn't name the humerus.
- A landmark's words must be in the passage cited for it. Cite the page that uses the term (`landmark_src`), or use the source's own term. The check compares word beginnings; `landmark_note` with a reason overrides it.
- Write `text`, `training_areas_why` and every reason yourself. Seven words in a row from Gray's, Wikipedia or a university page fail: anatomical phrases run to six ("upper two thirds of the lateral"), so seven means a lifted sentence.
- Say where the muscle attaches. Leave out dissection, variations and history.
- Start a head's line in the parent record with "Long head:" and so on.

## Heads and parts

- A head or part is its own record with the attachments the text gives it, and the shared insertion when the heads end in one tendon.
- It takes its muscle's actions, with the muscle's role, at every joint the head itself crosses. An action on a head is on the muscle too.
- Where a head doesn't cross the joint, or a source gives the action to another head, write an `[[except]]` with the reason. The check fails on any difference without one.
- Gray's often gives one action for a group of muscles. Give it to each muscle the sentence names and divide it no further.

## Actions

- **Positions.** An action that holds only when the arm, neck or other body part is already in a certain **position** ("when the arm is raised", "when already partly extended") is left out, and noted under `[notes]` as `"<id> positions"`. Record it only if another source gives it without the condition.
- **Head or neck.** Follow the source's word. "Head" is `atlanto_occipital`, and only for a muscle or part with a recorded attachment on the skull. "Neck", "spine" or "column" is `cervical_spine`. When a source says both, or two counted sources say one each, record both, each citing a source for its word. The same goes for side bending and turning. `tools/consistency.py` lists breaks and a test fails on one.
  - If this rule would move one joint of a muscle both ways (flexion and extension), treat it as opposite directions and don't record both. Sternocleidomastoid's head joint was settled by a study that speaks about each level.
  - Head only: rectus capitis anterior, `atlanto_occipital` flexion.
  - Neck only: longus colli, `cervical_spine` flexion.
  - Both: splenius capitis extends the head (Gray's) and the neck (Loyola). OpenStax's head and neck table names "Skull; vertebrae" as what its muscles move, which counts as naming both.
  - Said to move the head, no skull attachment: obliquus capitis inferior stays on `cervical_spine`, with the source's word in `text`.
  - Skull attachment, no source says head: spinalis capitis stays on `cervical_spine`.
- **Fixed end and sides are not positions.** An action that depends only on which end is fixed ("acting from above", "when the head is fixed", "when the hyoid is fixed"), or on one side or both sides working, is an ordinary action. Record it when a source in "Which source" gives it, and say which in the action's `text`. Examples: the scalenes raise the upper ribs ("Acting from above.") and, both sides together, flex the neck ("Both sides, acting from below."); both sternocleidomastoids extend the head ("Both sides.") and, head fixed, help raise the chest ("Both sides, head fixed."). Sternocleidomastoid's neck extension "when already partly extended" is a position and stays out.
- **Roles.** Only from a general statement about the muscle: "major", "chief", "main", "prime mover" give `prime_mover`; "assists", "helps to", "to a less extent" give `synergist`; holding a joint together gives `stabiliser`. A worked example ("to lift a cup") is never a source. "Powerful" isn't a role. Otherwise leave it out.
- "By its continued action it extends the wrist" isn't a position: the muscle does this after its first action. Record it, and take the role from the sentence ("assists" gives `synergist`).
- "Protects the joint", "holds the head in the socket": movement `stabilization`, role `stabiliser`.
- "Tenses a fascia" and other effects that move no joint are left out.
- **Rotation.** For a limb, `medial_rotation` or `lateral_rotation`. For the neck and trunk, "toward the same side" is `ipsilateral_rotation` and "toward the opposite side" is `contralateral_rotation`. When no source says which side, leave the rotation out and note it.
- **Which finger or toe joint.** Use the joints a source names. If none names one, use the joint at the base of the bone the insertion names: first phalanx gives `metacarpophalangeal` (or `metatarsophalangeal`), middle or distal gives `interphalangeal_hand` (or `interphalangeal_foot`). Say so under `[notes]`.
- **Gray's phalanx numbers.** The first row is the one that articulates with the metacarpals (`gray:230:19603`), so it's the proximal phalanx. The second row is the middle one and the ungual phalanx the distal one. The thumb has only a first and an ungual.

## Old names

Gray's uses older names (Peronaeus, digiti quinti proprius, Sternocleidomastoideus). Look in this order, and never decide from memory that two names are one muscle:

1. The `english_synonyms` and Latin name in the canonical list.
2. A list of the names Gray's uses, if you keep one.
3. The Wikipedia page's lead, which often says what the muscle "was called", and any redirect.
4. Search the OCR for a distinctive word of the name (`grep -n "quinti"`).

Add what works to `search`, OCR misspellings included ("SubanconaBUS"). The extractor already allows for a garbled "ae". A search word can match other muscles ("Biceps" also finds the thigh), so read which muscle each passage means. Muscles of the eye, ear, tongue and larynx are outside Gray's muscle chapter, and `extract.py` searches the whole book.

## Vocabulary

Single bones exist: `cervical_vertebra_1` to `_7` (the atlas is 1, the axis 2), `thoracic_vertebra_1` to `_12`, `lumbar_vertebra_1` to `_5`, `rib_1` to `_12`, `metacarpal_1` to `_5`, `metatarsal_1` to `_5`, and `hand_proximal_phalanx_1` to `_5`, `hand_middle_phalanx_2` to `_5`, `hand_distal_phalanx_1` to `_5`, with the same for `foot_`. Digit 1 is the thumb or great toe. Use the single bone when the source says which, and the group (`ribs`, `cervical_vertebrae`) when it doesn't. A range ("ribs 5 to 7") is one entry per bone, or the group with the range in `text` when it's long or varies.

Anything else missing (a structure, a joint, a movement) goes in a file in `vocab/extra/`:

```json
{"bones": {"new_structure": "soft_tissue"}, "joints": {"elbow": ["stabilization"]}}
```

The kind is `bone`, `cartilage` or `soft_tissue`. Check `vocab/*.json` and the other files in `vocab/extra/` first and reuse a name that exists. A muscle that attaches to another muscle uses the bone `muscle`, and names it in `landmark`.

A file in `vocab/words/` teaches the cross-check new words: `{"bones": {"trochanter": "femur"}, "movements": {"\\bdilat": "dilation"}}`. Movement keys are regular expressions.

## Cross-check

The script reads the university pages in `refs` and the Wikipedia infobox by itself, for heads and parts too. You can't choose what they say. It compares bones and movements. Read landmarks, nerves and roles yourself and put conflicts under `[notes]`.

OpenStax is prose, so you enter it in `[[second]]` blocks. A muscle needs one for every OpenStax passage that gives it a movement or an attachment, listing everything the passage says about it. When a word in the passage belongs to another muscle, list it under `not_claimed` with the reason:

```toml
not_claimed = { abduction = "the sentence gives abduction to the other muscle" }
```

`make_records.py` fails until this is complete. It reads the common movement and bone words, so read the passage too.

In `data/crosscheck/<region>.toml`:

```toml
[biceps_brachii_muscle]
action = "one reason for every source that differs and adds nothing to ours"
action_Wikipedia = "a separate reason for one source"
origin_Loyola_unread = "what the words mean, or add them to vocab/words/"

[notes]
"teres_minor_muscle nerve" = "..."
```

A source that has something your record lacks needs its own `<field>_<Source>` reason, so an old reason can't cover a new difference. The reasons are checked for copied wording too.

`unread` means a source says something the script can't read. Add the word to your `vocab/words/` file if it names a bone or movement.

## Training areas

The ids are in `vocab/training_areas.json`. Match by name and position, or by training action: if someone training that training area would expect this muscle to light up, map it and say why in `training_areas_why`. The mapping is our own judgement and the data says so. Teres major maps to `lats`. Leave the list empty when nothing fits.
