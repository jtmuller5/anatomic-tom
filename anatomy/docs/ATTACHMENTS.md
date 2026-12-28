# Where each muscle attaches: computed positions

**Nobody measured these.** Each patch is computed by us: the record names the bone (and often a landmark), and the BodyParts3D shapes show where the muscle meets that bone. The data file says so, and keeps the BodyParts3D credit (CC BY 4.0, modified).

## Run it

```bash
npm ci && uv sync --group mesh
uv run --group mesh python tools/attach.py                 # every record in this folder
uv run --group mesh python tools/attach_screen.py          # each patch's extent against its record's words
uv run --group mesh python tools/attach_compare.py         # needs ATLAS_SOURCES
uv run python scripts/check_attachments_doc.py --write     # the tables in this file
uv run --group mesh pytest -q
```

`--ref <branch>` also reads records from a branch, and `--shapes-ref <branch>` reads the muscle-to-shape links from one. The run prints every attachment that got no patch and every conflict. Run it again whenever records or shape links change; a test warns when the file is older than the records.

| File | Holds |
|---|---|
| `attachments.json` (beside the other atlas data) | `patches`, `none` (with a reason each), `conflicts` |
| the `sources` entry for it | computed, not measured, credit |
| `attachments-models.md` | the comparison with the models, per muscle (repository only) |

A patch has `muscle`, `side`, `role`, `bone`, `bone_fma`, `entries` (indices into the record's `origins` or `insertions`), `point`, `vertices`, `triangles` (atlas frame, metres, lying on the bone), `method`, `confidence`, `why`, `gap_mm`, `area_mm2`, `landmarks` and `mirror_mm`.

## Method

1. **Bone.** Only the bone the record names. A group ("ribs") keeps the members the muscle touches. Ilium, ischium and pubis are one hip bone shape.
2. **Ends.** The points where the shape meets each end's bones, farthest from the other end's bones, mark the two ends. Position is then measured along the muscle's surface.
3. **Contact** (`method: contact`). Bone within 3 to 6 mm of the shape, on the right end (origin up to 0.8 of the length, insertion from 0.6). The end rule is off for long strips (linea aspera, dorsal surface).
4. **Short shape** (`projected`). If the shape stops up to 30 mm short, its last tenth is carried on to the bone. Where several shapes share a name (costal cartilages, discs), only the nearest gets it.
5. **Shared tendon** (`shared_tendon`). A head whose shape stops short takes the whole muscle's contact.
6. **Vertebrae.** Where the record says spinous or transverse process, the patch is limited to it.
7. **The part named.** A patch is cut to what the record's words allow (`atlas/attach_extent.py`): a half, third, quarter or two thirds of a long bone, its middle, a named knob or end, the base of a hand or foot bone, the upper or lower edge of a rib. Where the words name a share of a ridge, line, crest or fossa, whose ends the shapes do not show, nothing is cut and the patch is marked low. So is a patch that lies wholly outside the part named.
8. **Which rib or vertebra.** Of a group, only the members the words name ("first rib", "ribs 3 to 5", "T6 to T10", "lower eight ribs"); "three or four" takes four. Costal cartilages have no numbers in the shapes, so those are not checked.
9. **Same bone at both ends** (intercostals, the short back muscles). The origin is decided from the record's words, once for both sides: "the rib underneath" means the origin is the upper rib, so on each rib the origin is its lower side. Where the record does not say which bone of the pair is the origin (interspinales, the neck and lumbar intertransversarii except the medial lumbar), nothing is marked and the data says so.
10. **Nothing** is drawn for fascia, skin, membranes, ligaments or other muscles, for bones or muscles with no shape, past 30 mm, or where origin and insertion fall on the same spot. A missing Achilles tendon is said in plain words: "The 3D shape has no Achilles tendon, so there is no mark on the heel bone".

## Confidence

- **high**: contact within 2 mm, on the expected end, one named bone, at least 30 mm², the muscle's own shape.
- **medium**: contact, but one of those is missing.
- **low** (show as "approximate"): projected, shared tendon, only at the unexpected end, split by vertebra process or by the two sides of a bone, a shape bigger than the muscle, two hip bone parts in one patch, a part of the record that cannot be placed, more than 15 mm from a named landmark, or left and right more than 15 mm apart (or found on one side only).

**Mixed confidence.** One origin or insertion line can have several patches (several ribs). If any of them is low, the line is approximate. Read `confidence` on each patch; there is no separate field. A clipped patch is at most medium.

## Results

From the records of all 14 regions, 2026-12-25.

<!--gen:counts-->
339 records; 327 name a bone or other structure, and 217 of those have at least one patch. 1,876 patches: **622 high, 485 medium, 769 low**. 1,153 attachments (counted per side) got none.
<!--/gen-->

<!--gen:regions-->
| Region | Muscles with a patch | High | Medium | Low | None |
|---|---|---|---|---|---|
| shoulder | 9 | 18 | 12 | 8 | 12 |
| arm | 9 | 24 | 12 | 2 | 32 |
| forearm | 28 | 102 | 50 | 32 | 66 |
| hand | 14 | 63 | 28 | 11 | 44 |
| thigh | 16 | 39 | 31 | 12 | 56 |
| hip | 11 | 32 | 18 | 18 | 26 |
| leg | 15 | 54 | 36 | 10 | 58 |
| foot | 16 | 54 | 30 | 18 | 62 |
| head | 25 | 65 | 17 | 11 | 285 |
| neck | 19 | 56 | 26 | 42 | 182 |
| back | 32 | 32 | 100 | 413 | 143 |
| thorax | 13 | 61 | 91 | 181 | 66 |
| abdomen | 6 | 18 | 26 | 11 | 45 |
| pelvis | 4 | 4 | 8 | 0 | 76 |
<!--/gen-->

Most of the low ones are in the back and thorax: groups of vertebrae and ribs, and the whole-spine multifidus.

<!--gen:reasons-->
Why there is no patch: 676 attach to soft tissue; 260 have no muscle shape on that side; 102 name a bone with no shape; 40 are where origin and insertion fall on the same spot; 24 are where the record does not say which bone is the origin; 11 are the other side of a one-sided mark; 8 are the heel, which the shapes have no Achilles tendon to reach; 17 are where the shape stops short of the bone; 15 are where the shape meets the bone only at the wrong end or part.
<!--/gen-->

**Left and right.** A test per muscle: no bone has one colour on the left and the other on the right.

<!--gen:sides-->
13 marks in 7 muscles are on one side only, each with a reason in `none`. 7 left and right patch points are more than 20 mm apart once mirrored.
<!--/gen-->

The ones more than 20 mm apart are all marked low: iliacus on the sacrum, psoas on L5, subclavius on the clavicle, internal intercostals on a costal cartilage, multifidus on L1 and L2 (the two shapes meet the bone over different amounts), and external intercostals on rib 2 (both sides cover about the same ground; the point chosen to stand for a long curved patch falls at different places).

**Extent.** `tools/attach_screen.py` finds no patch outside the part its record names, and no rib or vertebra the record leaves out, among the words it can read. It also lists 742 patches whose words of place bound nothing: tips, edges and faces, which say where on a part and not how much of the bone. About 270 of those are already low. They were checked by kind, not one by one; the ones on bones other than long bones, ribs and vertebrae are the least checked. Of the 72 long-bone patches over 60% of the bone, the wide ones are records that name the whole length, a side of the shaft or an edge (interossei, triceps, the vasti, the toe tendons).

Checks, one test per muscle: every patch lies on the named bone (within 0.5 mm, corners and insides), on the right side, and apart from the other end's patch; every recorded attachment has a patch or a reason. Of 110 landmark checks, 108 are within 15 mm; the other two are the two sides of obturator internus (19 mm: the rule finds the outer face of the greater trochanter, the record says its medial surface). Left and right patch points mostly agree within 3 mm.

## Comparison with models

arm26, gait2392, Rajagopal 2016 and MyoTorso. MoBL-ARMS, MyoArm and MyoHand were not read. Each model bone mesh is laid on ours (rotation, translation, one scale).

A model often draws one muscle as several lines. Every line end is measured against our patches of that muscle and end, and the worst line is reported. Per muscle: [attachments-models.md](../data/crosscheck/attachments-models.md).

<!--gen:models-->
**141 muscle ends on 47 muscles.**

| | Median mm | Three quarters within | Nine in ten within | Within 15 mm | Over 30 mm |
|---|---|---|---|---|---|
| worst line of each end | 8 | 14 | 27 | 209 of 270 | 25 |
| every line end | 8 | 17 | 29 | 459 of 643 | 62 |

| Our confidence | Ends | Median mm, worst line | 90th centile mm |
|---|---|---|---|
| high | 108 | 7 | 15 |
| medium | 83 | 9 | 25 |
| low | 33 | 8 | 32 |

(Ends whose left and right or whose pieces differ in confidence are left out of this table.)

Not compared: 73 line ends whose point floats over 40 mm from its own model bone, 16 where we have no patch, and 16 on a bone we did not fit.
<!--/gen-->

**Uncertainty of the alignment:** limb bones and vertebrae fit to 3 to 8 mm, the sacrum to 14 mm, the rib cage to 16 to 21 mm. A surface fit does not pin down the twist of a long bone about its own axis, so the true error there can be larger than the fit says. A path point is also often a via point in a tendon, not the attachment.

**No model covers** the shoulder muscles, most of the forearm, the hand, head or neck. Those are checked by geometry and pictures only.

**Differences over 30 mm**

| Muscle, end, model | Worst mm | Why |
|---|---|---|
| external oblique, insertion, gait2392 | 123 | the model's one line ends at the pubis; our patch is on the iliac crest only (marked low) |
| internal oblique, insertion, MyoTorso | 92 | the model ends on the ribs; our patches are on the cartilages in front, carried there from a short shape (low) |
| multifidus lumborum, origin, MyoTorso | 42 | single lines outside our patches |
| quadratus lumborum, origin, MyoTorso | 90 (10 of 12) | some model lines run from a vertebra up to the rib, so their lower end is one of our insertions, not an origin |
| quadratus lumborum, insertion, MyoTorso | 35 (4 of 36); the right side is 36 | the same lines |
| iliocostalis lumborum, insertion, MyoTorso | 81 (16 of 24) | the model also ends lines on lumbar vertebrae; our record names ribs only |
| iliocostalis lumborum, origin, MyoTorso | 30 (1 of 20) | one line at the edge of the limit |
| longissimus thoracis, origin and insertion, MyoTorso | 56, 42 (9 of 51, 1 of 52) | single fascicles outside our patches; the shape also stops short of the ilium |
| piriformis, origin, Rajagopal | 52 | the model's point floats 24 mm in front of its own sacrum; gait2392's point agrees with us |
| rectus abdominis, insertion, MyoTorso | 45 | a point near the midline on a rib cage that fits only to 16 mm |
| fibularis tertius, origin, gait2392 | 39 | the model's point is above the top of our muscle shape |
| adductor magnus, origin, Rajagopal | 31 (2 of 8) | one of four lines; the hip bone is one shape and our patch is on one part of it |
| psoas major, origin, Rajagopal | 30 (1 of 2) | the model has no lumbar spine, so its point sits off the bone |

The reasons for the trunk rows come from where the model's lines start and end; the individual lines were not traced.

**The check is not fully independent.** After the first results, the end rule was turned off for long strips of bone (it had cut off adductor magnus's upper insertion), and the ends of both obliques and quadratus lumborum were told apart by height, because the models list their lines both ways.

## Where shape and record disagree

No muscle was found resting on a different bone instead of the one its record names at a limb end. The cases below are places where the shape does not reach the named bone. All read as a short or incomplete shape, not a wrong record. Nobody has confirmed that.

| Muscle | Record says | The shape |
|---|---|---|
| iliocostalis lumborum, origin | lumbar, T11 and T12 spinous processes | starts on sacrum and hip bone, 14 to 41 mm short |
| iliocostalis thoracis, insertion | also C7 | stops among the ribs, 17 to 19 mm short |
| longissimus thoracis, origin | also the iliac crest | sacrum and vertebrae only, 14 to 17 mm short |
| semispinalis thoracis, insertion | C6 and C7 spinous processes | ends lower, 9 to 26 mm short |
| gastrocnemius (both heads), soleus, insertion | calcaneus | has no Achilles tendon: 71 to 154 mm short |
| occipitalis, right origin | mastoid part of the temporal bone | stops 7 mm short, on the occipital; carried on to the temporal, marked low |

The calf is the most visible gap: these three show no insertion. The records' landmark ("posterior surface of the calcaneus") could be drawn from the bone's shape alone as a marked approximation; that is not done.

**Short shapes carried past another bone.** In these the shape's end rests on a bone the record does not name, and the patch was carried on to the named one (all marked low): internal oblique (sternum, for costal cartilage), rhomboid minor (C6, for T1), adductor hallucis (first metatarsal and sesamoid, for the great toe's first phalanx), flexor hallucis brevis (medial cuneiform, for cuboid), flexor pollicis brevis (trapezoid, for scaphoid), lumbricals of the hand (a middle phalanx, for a proximal one), extensor digitorum (proximal phalanges, for distal), extensor hallucis longus (proximal phalanx, for distal), tibialis posterior (first metatarsal, for fourth), transversus thoracis (ribs, for cartilage). Most look like tendons that end early. Nobody has confirmed that.

## Pictures

`tools/attach_pictures.py` draws them. Pictures were looked at for 27 main training muscles, psoas, iliacus, adductor magnus and these: fibularis longus, extensor digitorum longus, abductor pollicis longus, anconeus, flexor carpi ulnaris, the three intercostals, medial lumbar intertransversarii, subclavius, adductor hallucis. Gastrocnemius and soleus have no heel mark, as said above.

## Known limits

- A patch is where the shape lies on the named bone near that end. A muscle that rests on a bone it passes over can be marked there too. The coracoid process is left out when the record names other scapula landmarks only; nothing else is filtered like this.
- A patch is drawn as the outline around the marked corners on each bone triangle, so it fills notches. Typically the drawn area equals the marked area; one in twenty is over 1.13 times it, the worst 1.56.
- Where a record names a group of bones without numbers, which members are marked is the shape's choice.
- The multifidus shape runs the whole spine, so its regional patches are all approximate.
- Interspinales and most intertransversarii get nothing: the record does not say which vertebra is which end.
- Cutting to a part uses our own numbers for "upper third" and the like, with 7% of the bone's length to spare. They limit a mark; they do not place it.
- Marks are approximate for infraspinatus, supraspinatus, vastus lateralis and medialis, sartorius and adductor magnus origins among the main muscles, mostly because the record names a share of a fossa, ridge or line.
- Landmarks are checked for 15 kinds only, and only where the record's words match.
