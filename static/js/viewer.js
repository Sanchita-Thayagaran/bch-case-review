import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { OBJLoader } from "three/addons/loaders/OBJLoader.js";

const container = document.getElementById("viewer");
const statusLine = document.getElementById("viewer-status");
container.style.width = "100%";
container.style.height = "500px";
const modelUrl = container.dataset.modelUrl;

const COLORS = [0xe8dcc4, 0xd9c9a8, 0xcdb892, 0xc0a080, 0xb8a07a, 0xd4c4a0];
const PARTS = container.dataset.parts.split(",").filter(Boolean).map((name, i) => ({
  name,
  file: name.toLowerCase() + ".obj",
  color: COLORS[i % COLORS.length],
}));

function setStatus(text) {
  statusLine.textContent = text;
}

let renderer;
try {
  renderer = new THREE.WebGLRenderer({ antialias: true });
} catch (error) {
  setStatus("The 3D view is not available because this browser has WebGL turned off.");
  throw error;
}
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(container.clientWidth, container.clientHeight);
container.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf0f4f8);

const camera = new THREE.PerspectiveCamera(
  45, container.clientWidth / container.clientHeight, 0.1, 100
);
camera.position.set(0, 0, 10);

scene.add(new THREE.HemisphereLight(0xffffff, 0x888888, 0.8));
const light = new THREE.DirectionalLight(0xffffff, 1);
light.position.set(5, 5, 5);
scene.add(light);

const knee = new THREE.Group();
scene.add(knee);

// Non-destructive cutting plane: a material-level clipping plane hides geometry
// on one side at render time. The OBJ files and meshes are never modified.
// `clipPlanes` is shared by every material; it is empty (no clipping) until enabled.
renderer.localClippingEnabled = true;
const clipPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
const clipPlanes = [];

function makeMaterial(color) {
  return new THREE.MeshStandardMaterial({ color, side: THREE.DoubleSide, clippingPlanes: clipPlanes });
}

async function loadBones() {
  const loader = new OBJLoader();
  const objects = await Promise.all(
    PARTS.map((part) => loader.loadAsync(modelUrl + part.file))
  );
  objects.forEach((obj, i) => {
    obj.name = PARTS[i].name;
    obj.traverse((child) => {
      if (child.isMesh) child.material = makeMaterial(PARTS[i].color);
    });
    knee.add(obj);
  });
  if (new THREE.Box3().setFromObject(knee).isEmpty()) {
    throw new Error("Model files are empty");
  }
}

function buildShapeKnee() {
  function addPart(name, geometry, color, y) {
    const mesh = new THREE.Mesh(geometry, makeMaterial(color));
    mesh.name = name;
    mesh.position.y = y;
    knee.add(mesh);
    return mesh;
  }
  addPart("Femur", new THREE.CylinderGeometry(0.5, 0.6, 3, 32), 0xe8dcc4, 1.8);
  addPart("Cartilage", new THREE.CylinderGeometry(0.65, 0.65, 0.15, 32), 0x7fb3d5, 0.2);
  addPart("Tibia", new THREE.CylinderGeometry(0.6, 0.45, 3, 32), 0xd9c9a8, -1.4);
  const kneecap = addPart("Patella", new THREE.SphereGeometry(0.35, 32, 16), 0xc0a080, 0.3);
  kneecap.position.z = 0.75;
}

// BodyParts3D files are z-up; three.js is y-up, so turn the model upright.
// Then scale it to about 6 units and move its centre to the origin.
function fitModel() {
  let box = new THREE.Box3().setFromObject(knee);
  const size = box.getSize(new THREE.Vector3());
  if (size.z > size.y) knee.rotation.x = -Math.PI / 2;
  knee.scale.setScalar(6 / Math.max(size.x, size.y, size.z));
  knee.updateMatrixWorld(true);
  box = new THREE.Box3().setFromObject(knee);
  knee.position.sub(box.getCenter(new THREE.Vector3()));
}

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.saveState();

document.getElementById("reset-view").addEventListener("click", () => {
  controls.reset();
});

const markers = new THREE.Group();
scene.add(markers);
const markerGeometry = new THREE.SphereGeometry(0.08, 16, 16);
const markerMaterial = new THREE.MeshStandardMaterial({ color: 0xe53935, clippingPlanes: clipPlanes });
const markersUrl = container.dataset.markersUrl;
const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]").value;
let usingFallback = false;
let pendingSaves = 0;
let clearingMarkers = false;

async function api(url, options) {
  const response = await fetch(url, options);
  if (response.redirected || !response.ok) {
    throw new Error("Request failed: " + response.status);
  }
  return response;
}

function addMarkerMesh(worldPoint, part) {
  const marker = new THREE.Mesh(markerGeometry, markerMaterial);
  marker.position.copy(worldPoint);
  marker.userData.part = part;
  marker.visible = part ? part.visible : true;
  markers.add(marker);
  return marker;
}

// Saved in the knee's own coordinates, so markers stay on the bone
// even if the fit or scale changes later.
async function saveMarker(worldPoint, part) {
  const local = knee.worldToLocal(worldPoint.clone());
  const response = await api(markersUrl, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
    body: JSON.stringify({ x: local.x, y: local.y, z: local.z, part: part ? part.name : "" }),
  });
}

async function loadMarkers() {
  knee.updateMatrixWorld(true);
  const response = await api(markersUrl);
  const data = await response.json();
  data.markers.forEach((saved) => {
    const part = knee.children.find((p) => p.name === saved.part) || null;
    const world = knee.localToWorld(new THREE.Vector3(saved.x, saved.y, saved.z));
    addMarkerMesh(world, part);
  });
}

function buildPartToggles() {
  const partsBox = document.getElementById("parts");
  knee.children.forEach((part) => {
    const label = document.createElement("label");
    const box = document.createElement("input");
    box.type = "checkbox";
    box.checked = true;
    box.addEventListener("change", () => {
      part.visible = box.checked;
      markers.children.forEach((marker) => {
        if (marker.userData.part === part) marker.visible = box.checked;
      });
    });
    label.append(box, " " + part.name + " ");
    partsBox.append(label);
  });
}

const opacity = document.getElementById("opacity");
function applyOpacity() {
  const value = opacity.value / 100;
  knee.traverse((child) => {
    if (child.isMesh) {
      child.material.opacity = value;
      child.material.transparent = value < 1;
      child.material.depthWrite = value === 1;
      child.material.needsUpdate = true;
    }
  });
}
opacity.addEventListener("input", applyOpacity);

// Cutting plane controls. Must run after fitModel(), so the bounds are final.
// The plane lives in world space; the slider spans the model's bounds on the chosen axis.
function setupCutting() {
  const enable = document.getElementById("cut-enable");
  const axisSelect = document.getElementById("cut-axis");
  const slider = document.getElementById("cut-position");
  const bounds = new THREE.Box3().setFromObject(knee);
  const size = bounds.getSize(new THREE.Vector3());
  const helper = new THREE.PlaneHelper(clipPlane, Math.max(size.x, size.y, size.z) * 1.2, 0x1e88e5);
  helper.visible = false;
  scene.add(helper);

  function updatePlane() {
    const axis = axisSelect.value;
    const t = slider.value / 100;
    const position = bounds.min[axis] + (bounds.max[axis] - bounds.min[axis]) * t;
    clipPlane.normal.set(0, 0, 0);
    clipPlane.normal[axis] = 1;
    // Keeps everything with coordinate >= position on the chosen axis.
    clipPlane.constant = -position;
  }

  function applyEnabled() {
    const on = enable.checked;
    axisSelect.disabled = !on;
    slider.disabled = !on;
    helper.visible = on;
    clipPlanes.length = 0;
    if (on) clipPlanes.push(clipPlane);
    scene.traverse((o) => { if (o.isMesh && o.material && o !== helper) o.material.needsUpdate = true; });
    updatePlane();
  }

  enable.addEventListener("change", applyEnabled);
  axisSelect.addEventListener("change", updatePlane);
  slider.addEventListener("input", updatePlane);
  applyEnabled();
}

const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
const markerMode = document.getElementById("marker-mode");
let downX = 0;
let downY = 0;
const activePointers = new Set();
let gestureCancelled = false;

function partOf(object) {
  while (object.parent && object.parent !== knee) object = object.parent;
  return object;
}

renderer.domElement.addEventListener("pointerdown", (event) => {
  activePointers.add(event.pointerId);
  if (activePointers.size === 1) {
    // A new gesture: only a plain left click or one finger can place a marker.
    gestureCancelled = event.button !== 0;
    downX = event.clientX;
    downY = event.clientY;
  } else {
    // A second finger means pinch or two-finger pan, never a marker.
    gestureCancelled = true;
  }
});

renderer.domElement.addEventListener("pointercancel", (event) => {
  activePointers.delete(event.pointerId);
  gestureCancelled = true;
});

renderer.domElement.addEventListener("pointerup", (event) => {
  activePointers.delete(event.pointerId);
  if (gestureCancelled || activePointers.size > 0) return;
  if (!markerMode.checked) return;
  if (clearingMarkers) return;
  if (Math.hypot(event.clientX - downX, event.clientY - downY) > 5) return;
  const rect = renderer.domElement.getBoundingClientRect();
  pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
  pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);
  // Raycaster ignores .visible, so only test the parts that are shown.
  const visibleParts = knee.children.filter((part) => part.visible);
  const hits = raycaster.intersectObjects(visibleParts, true)
  
    .filter((h) => clipPlanes.length === 0 || 
    clipPlane.distanceToPoint(h.point) >= 0);
  if (hits.length === 0) return;
  const point = hits[0].point.clone();
  const part = partOf(hits[0].object);
  const marker = addMarkerMesh(point, part);
  if (usingFallback) return;
  pendingSaves += 1;
  saveMarker(point, part).catch((error) => {
    console.warn(error);
    markers.remove(marker);
    setStatus("Could not save the marker. Refresh the page and try again.");
  }).finally(()=> {
    pendingSaves -= 1;
  });
});

document.getElementById("clear-markers").addEventListener("click", async () => {
  if (pendingSaves > 0){
    setStatus("Markers are still saving. Try Clear again in a moment.");
    return;
  }
  if (!confirm("Delete all markers on this case?")) return;
  
  if (!usingFallback) {
    clearingMarkers = true;
    try {
      await api(markersUrl, { method: "DELETE", headers: { "X-CSRFToken": csrfToken } });
    } catch (error) {
      console.warn(error);
      setStatus("Could not clear the markers. Refresh the page and try again.");
      return;
    }finally{
      clearingMarkers = false;
    }
  }
  markers.clear();
  setStatus("");
});

new ResizeObserver(() => {
  if (container.clientHeight === 0) return;
  camera.aspect = container.clientWidth / container.clientHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(container.clientWidth, container.clientHeight);
}).observe(container);

function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
}
animate();

setStatus("Loading 3D model...");
loadBones()
  .then(() => setStatus(""))
  .catch((error) => {
    console.warn("Could not load bone models, using simple shapes.", error);
    usingFallback = true;
    knee.clear();
    buildShapeKnee();
    setStatus("Could not load the bone models. Showing placeholder shapes, and markers won't be saved.");
  })
  .finally(() => {
    fitModel();
    buildPartToggles();
    applyOpacity();
    setupCutting();
    if (!usingFallback) {
      loadMarkers().catch((error) => {
        console.warn(error);
        setStatus("Could not load saved markers.");
      });
    }
  });