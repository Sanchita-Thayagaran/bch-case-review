import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { OBJLoader } from "three/addons/loaders/OBJLoader.js";

const container = document.getElementById("viewer");
container.style.width = "100%";
container.style.height = "500px";
const modelUrl = container.dataset.modelUrl;

const PARTS = [
  { name: "Femur", file: "femur.obj", color: 0xe8dcc4 },
  { name: "Tibia", file: "tibia.obj", color: 0xd9c9a8 },
  { name: "Fibula", file: "fibula.obj", color: 0xcdb892 },
  { name: "Patella", file: "patella.obj", color: 0xc0a080 },
];

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf0f4f8);

const camera = new THREE.PerspectiveCamera(
  45, container.clientWidth / container.clientHeight, 0.1, 100
);
camera.position.set(0, 0, 10);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(window.devicePixelRatio);
renderer.setSize(container.clientWidth, container.clientHeight);
container.appendChild(renderer.domElement);

scene.add(new THREE.HemisphereLight(0xffffff, 0x888888, 0.8));
const light = new THREE.DirectionalLight(0xffffff, 1);
light.position.set(5, 5, 5);
scene.add(light);

const knee = new THREE.Group();
scene.add(knee);

function makeMaterial(color) {
  return new THREE.MeshStandardMaterial({
    color, transparent: true, side: THREE.DoubleSide,
  });
}

async function loadBones() {
  const loader = new OBJLoader();
  const objects = await Promise.all(
    PARTS.map((part) => loader.loadAsync(modelUrl + part.file))
  );
  objects.forEach((obj, i) => {
    obj.name = PARTS[i].name;
    obj.traverse((child) => {
      if (child.isMesh) {
        if (!child.geometry.attributes.normal) {
          child.geometry.computeVertexNormals();
        }
        child.material = makeMaterial(PARTS[i].color);
      }
    });
    knee.add(obj);
  });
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

function fitModel() {
  let box = new THREE.Box3().setFromObject(knee);
  const size = box.getSize(new THREE.Vector3());
  if (size.z > size.y) knee.rotation.x = -Math.PI / 2;
  knee.scale.setScalar(6 / Math.max(size.x, size.y, size.z));
  knee.updateMatrixWorld(true);
  box = new THREE.Box3().setFromObject(knee);
  knee.position.sub(box.getCenter(new THREE.Vector3()));
}

try {
  await loadBones();
} catch (error) {
  console.warn("Could not load bone models, using simple shapes.", error);
  knee.clear();
  buildShapeKnee();
}
fitModel();

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

const startPosition = camera.position.clone();
const startTarget = controls.target.clone();

document.getElementById("reset-view").addEventListener("click", () => {
  camera.position.copy(startPosition);
  controls.target.copy(startTarget);
  controls.update();
});

const partsBox = document.getElementById("parts");
knee.children.forEach((part) => {
  const label = document.createElement("label");
  const box = document.createElement("input");
  box.type = "checkbox";
  box.checked = true;
  box.addEventListener("change", () => {
    part.visible = box.checked;
  });
  label.append(box, " " + part.name + " ");
  partsBox.append(label);
});

const opacity = document.getElementById("opacity");
opacity.addEventListener("input", () => {
  const value = opacity.value / 100;
  knee.traverse((child) => {
    if (child.isMesh) {
      child.material.opacity = value;
      child.material.depthWrite = value === 1;
    }
  });
});

window.addEventListener("resize", () => {
  camera.aspect = container.clientWidth / container.clientHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(container.clientWidth, container.clientHeight);
});

function animate() {
  requestAnimationFrame(animate);
  controls.update();
  renderer.render(scene, camera);
}
animate();