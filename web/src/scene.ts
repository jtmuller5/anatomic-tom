/** The 3D body: meshes, camera, picking, attachment markers and joint poses.
 *
 * All bones are one draw call and all muscles another (three.js BatchedMesh),
 * and each mesh stays separately visible, coloured, posed and tappable. Faded
 * meshes need their own transparent batch, so each kind has two.
 */
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { MeshoptDecoder } from "three/examples/jsm/libs/meshopt_decoder.module.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import type { Patch } from "./attachments";
import { addSkinAttributes, Follow } from "./follow";
import { choose, type Hit } from "./tap";
import { dataUrl, type Atlas, type Pack, type Side, type Vec3 } from "./data";
import { Poser, type Movement, type PlayedSide } from "./pose";

export interface Pose {
  move: Movement;
  /** 0 at the start of the movement, 1 at its end. */
  amount: number;
  side: PlayedSide;
}

export type Visibility = "show" | "fade" | "hide";
export interface View {
  muscles: Visibility;
  bones: Visibility;
  markers: boolean;
  fadeOthers: boolean;
  regions: Set<string>;
  selected: Set<string>;
  selectedId: string | null;
}

type Kind = "muscle" | "bone";
interface Part {
  kind: Kind;
  /** A muscle's shape id, or a bone id. */
  id: string;
  records: string[];
  regions: string[];
  side: Side;
  /** The mesh file name, which tells apart several shapes with one bone id. */
  mesh: string;
  box: THREE.Box3;
  geometry: number;
  /** Instance ids in the solid and faded batches, which are filled alike. */
  instance: number;
  visibility: Visibility;
}
interface Batches {
  solid: THREE.BatchedMesh;
  faded: THREE.BatchedMesh;
  parts: Part[];
}
type Job = { path: string; kind: Kind; id: string; side: Side; records: string[]; regions: string[] };
const meshName = (path: string) => path.split("/").pop()!.replace(/\.glb$/, "");

const MUSCLE = 0xb4574d;
const SELECTED = 0xff2d55;
const BONE = 0xbdb398;
const ORIGIN = 0xf08c00;
const INSERTION = 0x1c7ed6;
const FADED = 0.14;
const TAP_SLOP_PX = 8;

export class BodyScene {
  private renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(35, 1, 0.01, 100);
  private controls: OrbitControls;
  private batches: Partial<Record<Kind, Batches>> = {};
  private markers = new THREE.Group();
  private patches = new THREE.Group();
  private patchData: { muscle: string; patches: Patch[] } | null = null;
  private view: View | null = null;
  private pose: Pose | null = null;
  private follow: Follow | null = null;
  private poser: Poser;
  private pending = false;
  private marks: Record<string, number> = {};
  failed = new Set<string>();
  /** Muscle shapes taken off the body until "show all". */
  private hidden = new Set<string>();
  /** The framing asked for, done again when the stage changes size. Any drag drops it. */
  private framing: (() => void) | null = null;
  private muscleLoad: "waiting" | "done" = "waiting";
  private held = location.search.includes("hold-muscles");
  onPick: (shapeId: string | null) => void = () => {};

  constructor(private stage: HTMLElement, private atlas: Atlas) {
    const canvas = this.renderer.domElement;
    this.poser = new Poser(atlas.rig);
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    stage.prepend(canvas);
    this.controls = new OrbitControls(this.camera, canvas);
    this.controls.addEventListener("change", () => this.render());
    this.controls.addEventListener("start", () => (this.framing = null));
    const key = new THREE.DirectionalLight(0xffffff, 1.6);
    key.position.set(1, 2, 3);
    this.camera.add(key);
    this.scene.add(this.camera, new THREE.HemisphereLight(0xffffff, 0x444444, 1.6), this.markers, this.patches);
    new ResizeObserver(() => this.resize()).observe(stage);
    this.listenForTaps(canvas);
  }

  /** Draw on the next frame, only when something changed, to spare a phone's battery. */
  render(): void {
    if (this.pending) return;
    this.pending = true;
    requestAnimationFrame(() => {
      this.pending = false;
      this.renderer.render(this.scene, this.camera);
    });
  }

  /** Bones first, so there is a body to look at while the muscles arrive. */
  async load(say: (message: string) => void): Promise<void> {
    const bones: Job[] = this.atlas.skeleton.flatMap((b) => Object.entries(b.mesh.value)
      .map(([side, path]) => ({ path, kind: "bone" as const, id: b.bone, side: side as Side,
        records: [], regions: [] })));
    const region = new Map(this.atlas.muscles.map((m) => [m.id, m.region.value]));
    const muscles: Job[] = this.atlas.shapes.map((s) => ({ path: s.mesh, kind: "muscle", id: s.file,
      side: s.side, records: s.records, regions: s.records.map((id) => region.get(id)!) }));
    this.resize();
    await this.loadPack("bone", this.atlas.packs.bones, bones);
    this.resetView();
    this.refresh();
    this.marks.bones = performance.now();
    say("Loading muscles");
    await this.loadPack("muscle", this.atlas.packs.muscles, muscles);
    const { muscle, bone } = this.batches;
    if (muscle && bone) this.follow = new Follow([muscle.solid, muscle.faded], muscle.parts, bone.solid, bone.parts);
    this.applyPose();
    this.resetView();
    this.refresh();
    this.renderer.render(this.scene, this.camera);
    this.marks.all = performance.now();
    this.muscleLoad = "done";
    // Not awaited: the body can be used while the muscles learn their bones.
    if (!this.held) this.warmUp();
  }

  private warmUp(): void {
    void this.follow?.warmUp(() => this.render());
  }

  /** How much the movement held now still waits for: 0 once every muscle in it can follow. */
  waiting(): number {
    if (this.muscleLoad === "waiting") return 1;
    return this.follow?.waiting() ?? 0;
  }

  private async loadPack(kind: Kind, pack: Pack, jobs: Job[]): Promise<void> {
    if (!jobs.length) return;
    let bytes: ArrayBuffer;
    try {
      const response = await fetch(dataUrl() + pack.file);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      // The build gzips the pack; unpack it here so it works on any web server.
      const unpacked = response.body!.pipeThrough(new DecompressionStream("gzip"));
      bytes = await new Response(unpacked).arrayBuffer();
    } catch (error) {
      console.warn(`could not load ${pack.file}`, error);
      for (const job of jobs) this.failed.add(job.id);
      return;
    }
    const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    const loaded: { job: Job; geometry: THREE.BufferGeometry }[] = [];
    for (const job of jobs) {
      try {
        const [offset, length] = pack.entries[job.path]!;
        const gltf = await loader.parseAsync(bytes.slice(offset, offset + length), "");
        gltf.scene.updateMatrixWorld(true);
        gltf.scene.traverse((child) => {
          if (child instanceof THREE.Mesh) loaded.push({ job, geometry: plain(child) });
        });
      } catch (error) {
        console.warn(`could not load ${job.path}`, error);
        this.failed.add(job.id);
      }
    }
    this.addBatches(kind, loaded);
  }

  private addBatches(kind: Kind, loaded: { job: Job; geometry: THREE.BufferGeometry }[]): void {
    if (!loaded.length) return;
    let vertices = 0;
    let indices = 0;
    for (const { geometry } of loaded) {
      if (kind === "muscle") addSkinAttributes(geometry);
      vertices += geometry.attributes.position!.count;
      indices += geometry.index!.count;
    }
    const make = (faded: boolean) => {
      const material = new THREE.MeshStandardMaterial({
        roughness: 0.75, metalness: 0, transparent: faded, opacity: faded ? FADED : 1, depthWrite: !faded,
      });
      const batch = new THREE.BatchedMesh(loaded.length, vertices, indices, material);
      this.scene.add(batch);
      return batch;
    };
    const solid = make(false);
    const faded = make(true);
    const parts = loaded.map(({ job, geometry }) => {
      const id = solid.addGeometry(geometry);
      const instance = solid.addInstance(id);
      faded.addInstance(faded.addGeometry(geometry));
      const { path, ...about } = job;
      const part: Part = { ...about, mesh: meshName(path), box: geometry.boundingBox!.clone(), geometry: id, instance, visibility: "show" };
      geometry.dispose();
      return part;
    });
    this.batches[kind] = { solid, faded, parts };
  }

  /** The computed patches of one muscle, drawn while it is the one selected. */
  setPatches(muscle: string, patches: Patch[]): void {
    this.patchData = { muscle, patches };
    this.placeMarkers();
    this.render();
  }

  apply(view: View): void {
    this.view = view;
    this.refresh();
  }

  private refresh(): void {
    const view = this.view;
    if (!view) return;
    const color = new THREE.Color();
    for (const { solid, faded, parts } of Object.values(this.batches)) {
      for (const part of parts) {
        // While a movement plays on one side, only that side's muscle stays lit.
        const side = this.pose?.side ?? "both";
        const selected = part.kind === "muscle" && view.selected.has(part.id)
          && (side === "both" || part.side === side || part.side === "mid");
        let visibility = part.kind === "muscle" ? view.muscles : view.bones;
        if (part.kind === "muscle") {
          // Once muscles are taken off, the rest are solid: what was under them is the point.
          if (view.fadeOthers && view.selectedId && visibility === "show" && !this.hidden.size) visibility = "fade";
          if (view.regions.size && !part.regions.some((r) => view.regions.has(r))) visibility = "hide";
          if (this.hidden.has(part.id)) visibility = "hide";
          // What you picked stays visible, whatever the layers say.
          if (selected) visibility = "show";
        }
        part.visibility = visibility;
        solid.setVisibleAt(part.instance, visibility === "show");
        faded.setVisibleAt(part.instance, visibility === "fade");
        color.setHex(selected ? SELECTED : part.kind === "muscle" ? MUSCLE : BONE);
        solid.setColorAt(part.instance, color);
        faded.setColorAt(part.instance, color);
      }
    }
    this.placeMarkers();
    this.render();
  }

  private drawPatches(): void {
    for (const mesh of this.patches.children as THREE.Mesh<THREE.BufferGeometry, THREE.Material>[]) {
      mesh.geometry.dispose();
      mesh.material.dispose();
    }
    this.patches.clear();
    const view = this.view;
    if (!view?.markers || this.patchData?.muscle !== view.selectedId) return;
    for (const patch of this.patchData.patches) {
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute("position", new THREE.Float32BufferAttribute(patch.vertices.flat(), 3));
      geometry.setIndex(patch.triangles.flat());
      // Seen through the body, like the point markers: the muscle covers its own attachment.
      const mesh = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({
        color: patch.role === "origin" ? ORIGIN : INSERTION, side: THREE.DoubleSide,
        depthTest: false, transparent: true, opacity: 0.85,
      }));
      mesh.renderOrder = 9;
      mesh.matrixAutoUpdate = false;
      mesh.userData = { bone: patch.bone, mesh: patch.bone_fma, side: patch.side };
      mesh.matrix.copy(this.matrixFor(patch.bone, patch.bone_fma, patch.side));
      this.patches.add(mesh);
    }
  }

  private placeMarkers(): void {
    for (const marker of this.markers.children as THREE.Mesh<THREE.BufferGeometry, THREE.Material>[]) {
      marker.geometry.dispose();
      marker.material.dispose();
    }
    this.markers.clear();
    this.drawPatches();
    const view = this.view;
    const muscle = this.atlas.muscles.find((m) => m.id === view?.selectedId);
    if (!view?.markers || !muscle) return;
    const groups = [
      { list: muscle.origins, color: ORIGIN, shape: () => new THREE.SphereGeometry(0.014, 16, 12) },
      { list: muscle.insertions, color: INSERTION, shape: () => new THREE.OctahedronGeometry(0.02) },
    ];
    for (const { list, color, shape } of groups) {
      for (const attachment of list) {
        for (const [side, point] of Object.entries(attachment.coordinates?.value ?? {})) {
          const material = new THREE.MeshBasicMaterial({ color, depthTest: false, transparent: true });
          const marker = new THREE.Mesh(shape(), material);
          marker.renderOrder = 10;
          marker.position.set(...point);
          marker.userData = { bone: attachment.bone.value, side, rest: point };
          this.markers.add(marker);
        }
      }
    }
    this.applyPose();
  }

  /** Move the bones into a movement, or back to rest. */
  setPose(pose: Pose | null): void {
    const relight = pose?.side !== this.pose?.side;
    this.pose = pose;
    this.applyPose();
    if (relight) this.refresh();
    else this.render();
  }

  private matrixFor(bone: string, mesh: string, side: Side): THREE.Matrix4 {
    if (!this.pose) return new THREE.Matrix4();
    const { move, amount, side: played } = this.pose;
    return this.poser.matrix(move, amount, played, { bone, mesh, side });
  }

  /** Every bone at the far end of the held movement's steps, to see which can move. */
  private ends(): THREE.Matrix4[] {
    const { move, side } = this.pose!;
    const at = move.reverse_of ? 0 : 1;
    return this.batches.bone!.parts.map((p) => this.poser.matrix(move, at, side,
      { bone: p.id, mesh: p.mesh, side: p.side }));
  }

  private applyPose(): void {
    const bones = this.batches.bone;
    const matrices = (bones?.parts ?? []).map((part) => {
      const matrix = this.matrixFor(part.id, part.mesh, part.side);
      bones!.solid.setMatrixAt(part.instance, matrix);
      bones!.faded.setMatrixAt(part.instance, matrix);
      return matrix;
    });
    this.follow?.pose(this.pose ? matrices : null, () => this.ends());
    for (const patch of this.patches.children) {
      const { bone, mesh, side } = patch.userData as { bone: string; mesh: string; side: Side };
      patch.matrix.copy(this.matrixFor(bone, mesh, side));
      patch.matrixWorldNeedsUpdate = true;
    }
    for (const marker of this.markers.children) {
      const { bone, side, rest } = marker.userData as { bone: string; side: Side; rest: Vec3 };
      marker.position.set(...rest).applyMatrix4(this.matrixFor(bone, "", side));
    }
  }

  private resize(): void {
    const { clientWidth: width, clientHeight: height } = this.stage;
    if (!width || !height) return;
    this.renderer.setSize(width, height, false);
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
    this.framing?.();
    // setSize clears the canvas, so draw now. Waiting a frame would flash it blank.
    this.renderer.render(this.scene, this.camera);
  }

  private allParts(): Part[] {
    return Object.values(this.batches).flatMap((b) => b.parts);
  }

  private bounds(parts: Part[]): THREE.Box3 {
    const box = new THREE.Box3();
    for (const part of parts) box.union(part.box);
    if (box.isEmpty()) box.set(new THREE.Vector3(-0.5, 0, -0.2), new THREE.Vector3(0.5, 1.8, 0.2));
    return box;
  }

  /** Look at a box from an angle about the vertical (0 = from the front), far enough to fit it. */
  private frame(box: THREE.Box3, turn = 0): void {
    const centre = box.getCenter(new THREE.Vector3());
    const size = box.getSize(new THREE.Vector3());
    const wide = Math.abs(size.x * Math.cos(turn)) + Math.abs(size.z * Math.sin(turn));
    const deep = Math.abs(size.z * Math.cos(turn)) + Math.abs(size.x * Math.sin(turn));
    const half = Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2));
    const distance = 1.1 * Math.max(size.y, wide / this.camera.aspect) / (2 * half) + deep / 2;
    this.controls.target.copy(centre);
    this.camera.position.set(
      centre.x + distance * Math.sin(turn), centre.y, centre.z + distance * Math.cos(turn));
    this.controls.update();
    this.render();
  }

  /** The whole body from the front. */
  resetView(): void {
    this.framing = () => this.frame(this.bounds(this.allParts()));
    this.framing();
  }

  /** Turn to a side of the body, keeping what is in the middle and how close. */
  turn(degrees: number): void {
    const turn = THREE.MathUtils.degToRad(degrees);
    const away = this.camera.position.clone().sub(this.controls.target);
    const flat = Math.hypot(away.x, away.z);
    this.camera.position.set(this.controls.target.x + flat * Math.sin(turn),
      this.controls.target.y + away.y, this.controls.target.z + flat * Math.cos(turn));
    this.framing = null;
    this.controls.update();
    this.render();
  }

  private get azimuth(): number {
    return this.controls.getAzimuthalAngle();
  }

  /** Look at a box, never so close that the body around it is lost. */
  private close(box: THREE.Box3, turn: number): void {
    const size = box.getSize(new THREE.Vector3());
    box.expandByVector(new THREE.Vector3(
      Math.max(0, 0.3 - size.x), Math.max(0, 0.4 - size.y), Math.max(0, 0.3 - size.z)).multiplyScalar(0.5));
    this.framing = () => this.frame(box, turn);
    this.framing();
  }

  /**
   * Bring a muscle's shapes closer: one side of a pair, the tapped one or else
   * the left. A tap keeps the angle it was made from; a search turns to the muscle.
   */
  focus(shapes: Set<string>, side: "left" | "right" | null): void {
    const wanted = this.allParts().filter((p) => p.kind === "muscle" && shapes.has(p.id));
    const one = wanted.filter((p) => p.side === (side ?? "left") || p.side === "mid");
    const parts = one.length ? one : wanted;
    if (!parts.length) return;
    let turn = this.azimuth;
    if (!side) {
      const main = parts.reduce((a, b) => (volume(b.box) > volume(a.box) ? b : a));
      turn = THREE.MathUtils.degToRad(this.atlas.shapes.find((s) => s.file === main.id)?.turn ?? 0);
    }
    this.close(this.bounds(parts), turn);
  }

  /** Frame what a movement moves. Bending forward and back is seen from the side. */
  watch(pose: Pose): void {
    const bones = this.batches.bone?.parts ?? [];
    const at = pose.move.reverse_of ? 0 : 1;
    const box = new THREE.Box3();
    const still = new THREE.Matrix4();
    for (const part of bones) {
      const matrix = this.poser.matrix(pose.move, at, pose.side, { bone: part.id, mesh: part.mesh, side: part.side });
      if (!matrix.equals(still)) box.union(part.box).union(part.box.clone().applyMatrix4(matrix));
    }
    if (box.isEmpty()) return;
    const bends = /flexion|extension/.test(pose.move.movement) && pose.move.movement !== "lateral_flexion";
    this.close(box, bends ? (pose.side === "right" ? -Math.PI / 2 : Math.PI / 2) : this.azimuth);
  }

  private pick(x: number, y: number): string | null {
    const rect = this.renderer.domElement.getBoundingClientRect();
    const point = new THREE.Vector2(
      ((x - rect.left) / rect.width) * 2 - 1,
      -((y - rect.top) / rect.height) * 2 + 1,
    );
    const ray = new THREE.Raycaster();
    ray.setFromCamera(point, this.camera);
    const under = (cover: Part, part: Part) => this.atlas.through.some(
      ([a, b]) => cover.records.includes(a) && part.records.includes(b));
    const nearest = (batches: (THREE.BatchedMesh | undefined)[], shown: Visibility) => {
      const hits: Hit<Part>[] = [];
      for (const hit of ray.intersectObjects(batches.filter((b) => b !== undefined), false)) {
        const set = Object.values(this.batches).find((b) => b.solid === hit.object || b.faded === hit.object)!;
        const part = set.parts.find((p) => p.instance === hit.batchId)!;
        // A posed muscle is not where the batch has it: tried below.
        if (part.kind === "muscle" && this.follow?.moved(part)) continue;
        hits.push({ shape: part, distance: hit.distance });
      }
      for (const part of this.batches.muscle?.parts ?? []) {
        if (part.visibility !== shown || !this.follow?.moved(part)) continue;
        const distance = this.follow.hit(part, ray.ray);
        if (distance !== null) hits.push({ shape: part, distance });
      }
      return choose(hits.sort((a, b) => a.distance - b.distance), under);
    };
    // Faded shapes let the tap through, unless nothing solid is under the finger.
    const part = nearest([this.batches.bone?.solid, this.batches.muscle?.solid], "show")
      ?? nearest([this.batches.muscle?.faded], "fade");
    return part?.kind === "muscle" ? part.id : null;
  }

  /** Take these muscle shapes off the body. */
  hide(shapes: Set<string>): void {
    for (const id of shapes) this.hidden.add(id);
    this.refresh();
  }

  showAll(): void {
    this.hidden.clear();
    this.refresh();
  }

  get hiddenCount(): number {
    return this.hidden.size;
  }

  /**
   * Hide every muscle that lies over these shapes, as seen from where the camera
   * is now. The graphics chip draws each muscle in its own colour, and whatever
   * shows where the shapes are is in the way. Returns the share of the shapes
   * that no muscle covers afterwards.
   */
  uncover(shapes: Set<string>): number {
    const muscles = this.batches.muscle;
    if (!muscles) return 0;
    const { solid, faded, parts } = muscles;
    const { clientWidth: width, clientHeight: height } = this.stage;
    const target = new THREE.WebGLRenderTarget(width, height);
    const pixels = new Uint8Array(width * height * 4);
    const flat = new THREE.MeshBasicMaterial({ toneMapped: false });
    const color = new THREE.Color();
    const material = solid.material;
    const others = [this.batches.bone?.solid, this.batches.bone?.faded, faded, this.markers, this.patches]
      .filter((o) => o !== undefined);
    for (const other of others) other.visible = false;
    solid.material = flat;
    parts.forEach((part, i) => solid.setColorAt(part.instance, color.setRGB(((i + 1) % 256) / 255, (i + 1 >> 8) / 255, 0)));
    const draw = (show: (part: Part) => boolean) => {
      for (const part of parts) solid.setVisibleAt(part.instance, show(part));
      this.renderer.setRenderTarget(target);
      this.renderer.render(this.scene, this.camera);
      this.renderer.readRenderTargetPixels(target, 0, 0, width, height, pixels);
      this.renderer.setRenderTarget(null);
    };
    draw((part) => shapes.has(part.id));
    const mask: number[] = [];
    for (let p = 0; p < pixels.length; p += 4) if (pixels[p + 3]) mask.push(p);
    // Each round takes off what is on top; the round after finds what that covered.
    for (let round = 0; round < 12; round++) {
      draw((part) => !this.hidden.has(part.id) || shapes.has(part.id));
      const seen = new Map<number, number>();
      for (const p of mask) {
        const i = pixels[p]! + pixels[p + 1]! * 256 - 1;
        if (i >= 0 && !shapes.has(parts[i]!.id)) seen.set(i, (seen.get(i) ?? 0) + 1);
      }
      const over = [...seen].filter(([, count]) => count >= 3);
      if (!over.length) break;
      for (const [i] of over) this.hidden.add(parts[i]!.id);
    }
    let clear = 0;
    draw((part) => !this.hidden.has(part.id) || shapes.has(part.id));
    for (const p of mask) {
      const i = pixels[p]! + pixels[p + 1]! * 256 - 1;
      if (i >= 0 && shapes.has(parts[i]!.id)) clear++;
    }
    solid.material = material;
    flat.dispose();
    target.dispose();
    for (const other of others) other.visible = true;
    this.refresh();
    return mask.length ? clear / mask.length : 0;
  }

  /** A tap is one pointer that barely moved. Drags and pinches never select. */
  private listenForTaps(canvas: HTMLCanvasElement): void {
    const down = new Map<number, { x: number; y: number }>();
    let spoiled = false;
    // A tap opens the panel, which moves the stage's buttons up. Without this the
    // phone's own click then lands on whichever button arrived under the finger.
    canvas.addEventListener("touchend", (e) => e.cancelable && e.preventDefault(), { passive: false });
    canvas.addEventListener("pointerdown", (e) => {
      down.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (down.size > 1 || e.button !== 0) spoiled = true;
    });
    canvas.addEventListener("pointermove", (e) => {
      const start = down.get(e.pointerId);
      if (start && Math.hypot(e.clientX - start.x, e.clientY - start.y) > TAP_SLOP_PX) spoiled = true;
    });
    const end = (e: PointerEvent, cancelled: boolean) => {
      if (!down.delete(e.pointerId)) return;
      if (!cancelled && !spoiled) this.onPick(this.pick(e.clientX, e.clientY));
      if (!down.size) spoiled = false;
    };
    canvas.addEventListener("pointerup", (e) => end(e, false));
    canvas.addEventListener("pointercancel", (e) => end(e, true));
  }

  private onScreen(at: THREE.Vector3): { x: number; y: number } {
    const v = at.project(this.camera);
    const rect = this.renderer.domElement.getBoundingClientRect();
    return { x: rect.left + ((v.x + 1) / 2) * rect.width, y: rect.top + ((1 - v.y) / 2) * rect.height };
  }

  /** For the browser checks and measurements. */
  debug() {
    /** id: a bone id, a shape id, or a muscle id (its first shape on that side). */
    const find = (id: string, side: Side) => this.allParts()
      .find((p) => (p.id === id || p.records.includes(id)) && p.side === side);
    return {
      screenPoint: (id: string, side: Side) => {
        const part = find(id, side);
        if (!part) return null;
        return this.onScreen(part.box.getCenter(new THREE.Vector3()));
      },
      centre: (id: string, side: Side) => find(id, side)?.box.getCenter(new THREE.Vector3()).toArray() ?? null,
      camera: () => ({ position: this.camera.position.toArray(), target: this.controls.target.toArray() }),
      markers: () => this.markers.children.map((m) => m.position.toArray()),
      box: (ids: string[], side: Side) => {
        const box = this.bounds(this.allParts().filter((p) => ids.includes(p.id) && p.side === side));
        return [box.min.toArray(), box.max.toArray()];
      },
      /** Where a place in the body is on the page. */
      screen: (point: Vec3) => this.onScreen(new THREE.Vector3(...point)),
      parts: () => this.allParts().length,
      /** The middle of each drawn patch where it is now, and whether it is an origin. */
      patches: () => (this.patches.children as THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial>[])
        .map((mesh) => {
          mesh.geometry.computeBoundingBox();
          const at = mesh.geometry.boundingBox!.getCenter(new THREE.Vector3()).applyMatrix4(mesh.matrix);
          return { at: at.toArray(), origin: mesh.material.color.getHex() === ORIGIN };
        }),
      weighing: () => this.follow?.milliseconds ?? 0,
      weighed: () => this.follow?.ready ?? true,
      /** With ?hold-muscles, the muscles wait for this before they learn their bones. */
      release: () => this.warmUp(),
      /** Turn to a shape and uncover it, as the panel's button does, then put everything back. */
      uncovered: (shape: string) => {
        this.focus(new Set([shape]), null);
        const clear = this.uncover(new Set([shape]));
        this.showAll();
        return clear;
      },
      shown: () => this.allParts().filter((p) => p.kind === "muscle" && p.visibility === "show").map((p) => p.id),
      /** Where a point of one bone (its middle, if none is given) is in the held pose. */
      where: (bone: string, side: Side, point?: Vec3) => {
        const part = this.allParts().find((p) => p.kind === "bone" && p.id === bone && p.side === side);
        if (!part) return null;
        const at = point ? new THREE.Vector3(...point) : part.box.getCenter(new THREE.Vector3());
        return at.applyMatrix4(this.matrixFor(part.id, part.mesh, part.side)).toArray();
      },
      /** Hold a movement partway, for pictures and tests. */
      pose: (joint: string, movement: string, amount: number, side: PlayedSide) => {
        const move = this.poser.find(joint, movement);
        this.setPose(move ? { move, amount, side } : null);
        if (move) this.follow?.finish(this.ends());
      },
      ready: () => this.marks.all !== undefined,
      /** Turn is in degrees: 0 front, 90 the body's left, 180 back. box is [min, max] in metres. */
      look: (turn: number, box?: [Vec3, Vec3]) => this.frame(
        box ? new THREE.Box3(new THREE.Vector3(...box[0]), new THREE.Vector3(...box[1]))
          : this.bounds(this.allParts()), THREE.MathUtils.degToRad(turn)),
      /** Median time to pose and draw one frame of a movement, in ms. */
      playing: (joint: string, movement: string) => {
        const gl = this.renderer.getContext();
        const pixel = new Uint8Array(4);
        const move = this.poser.find(joint, movement)!;
        const times: number[] = [];
        for (let i = 0; i <= 30; i++) {
          const start = performance.now();
          this.setPose({ move, amount: i / 30, side: "both" });
          this.renderer.render(this.scene, this.camera);
          gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
          times.push(performance.now() - start);
        }
        this.setPose(null);
        times.sort((a, b) => a - b);
        return times[15]!;
      },
      stats: () => {
        const gl = this.renderer.getContext();
        const info = gl.getExtension("WEBGL_debug_renderer_info");
        const pixel = new Uint8Array(4);
        const times: number[] = [];
        for (let i = 0; i < 30; i++) {
          const start = performance.now();
          this.camera.position.x += i % 2 ? 0.001 : -0.001;
          this.renderer.render(this.scene, this.camera);
          // Reading a pixel waits until the frame has really been drawn.
          gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
          times.push(performance.now() - start);
        }
        times.sort((a, b) => a - b);
        return {
          renderer: String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER)),
          multiDraw: !!gl.getExtension("WEBGL_multi_draw"),
          calls: this.renderer.info.render.calls,
          triangles: this.renderer.info.render.triangles,
          frameMs: times[15]!,
          bonesMs: this.marks.bones!,
          allMs: this.marks.all!,
          width: this.renderer.domElement.width,
          height: this.renderer.domElement.height,
        };
      },
    };
  }
}

/** Positions in metres as plain floats, whatever packing the file used, plus normals. */
function plain(mesh: THREE.Mesh): THREE.BufferGeometry {
  const source = mesh.geometry as THREE.BufferGeometry;
  const position = source.attributes.position!;
  const points = new Float32Array(position.count * 3);
  const v = new THREE.Vector3();
  for (let i = 0; i < position.count; i++) {
    v.fromBufferAttribute(position, i).applyMatrix4(mesh.matrixWorld).toArray(points, i * 3);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.BufferAttribute(points, 3));
  const index = source.index
    ? Uint32Array.from(source.index.array)
    : Uint32Array.from({ length: position.count }, (_, i) => i);
  geometry.setIndex(new THREE.BufferAttribute(index, 1));
  geometry.computeVertexNormals();
  geometry.computeBoundingBox();
  source.dispose();
  return geometry;
}

function volume(box: THREE.Box3): number {
  const size = box.getSize(new THREE.Vector3());
  return size.x * size.y * size.z;
}
